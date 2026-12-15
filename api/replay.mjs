// Exercise the actual Bakery Orders routes against an isolated in-memory database.
import { interruptOrder } from './lost-response.mjs';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const load = file => import(pathToFileURL(resolve(process.argv[2] ?? '../bakery-orders', 'server', file + '.js')));
const { openDb } = await load('db');
const { seedIfEmpty } = await load('seed');
const { createApp } = await load('index');
const { addDays, localDate, localNow } = await load('util');
const db = openDb(':memory:');
seedIfEmpty(db, {demoPasswords: true});
const server = createApp(db);
await new Promise(done => server.listen(0, '127.0.0.1', done));
const base = 'http://127.0.0.1:' + server.address().port;
async function call(path, cookie, data, expected = 200, method = data ? 'POST' : 'GET') {
  const response = await fetch(base + '/api/' + path, {
    method,
    headers: {'content-type':'application/json', 'x-bakery':'1', cookie},
    body: JSON.stringify(data)
  });
  if (Array.isArray(expected)) {
    assert.ok(expected.includes(response.status), path + ' returned ' + response.status);
    return {status:response.status, body:await response.json()};
  }
  assert.equal(response.status, expected, path);
  return path === 'login' ? response.headers.get('set-cookie').split(';')[0] : response.json();
}
const login = username => call('login', '', {username, password:'demo1234'});
try {
  const staff = await login('counter1');
  const {products} = await call('bootstrap', staff);
  const line = (name, qty) => ({product_id:products.find(p => p.name === name).id, qty});
  let day = addDays(localDate(localNow('America/Los_Angeles')), 2);
  while (new Date(day + 'T12:00:00Z').getUTCDay() === 6) day = addDays(day, 1);
  const draft = {client_token:'training-1', customer_name:'Demo', customer_phone:'555-0142',
    pickup_at:day+'T10:00', payment_status:'paid',
    items:[{...line('Petit Pain Cake, 8″',1), instructions:'Happy Birthday'}, line('Mixed Fruit Tart, 8″',1), line('Baguette (Regular)',5)]};
  const {order} = await call('orders',staff,draft,201);
  const retry = await call('orders',staff,draft);
  assert.equal(retry.duplicate,true);
  assert.equal(retry.order.id,order.id);
  const query = db.prepare(await readFile(new URL('../sql/routing.sql',import.meta.url),'utf8'));
  const rows = () => query.all(order.id);
  assert.deepEqual(rows().map(r=>[r.section,r.pieces]), [['bread',5],['cakes',1],['tarts',1]]);
  console.table(rows());
  for (const [index, row] of rows().entries()) {
    const user = await login(row.section);
    const {tasks} = await call('departments/'+row.section+'/tasks',user);
    assert.equal(tasks.length,1);
    const task = 'tasks/'+tasks[0].id;
    await call(task+'/acknowledge',user,{});
    await call(task+'/ready',user,{});
    assert.equal(rows()[0].order_state,index === 2 ? 'ready' : 'open');
  }
  const result = await call('orders/'+order.id+'/collect',staff,{});
  assert.equal(result.order.status,'collected');
  console.log('PASS   One retry, one order, three tickets. Ready after all three. Pickup recorded.');

  // Start both requests before awaiting either response. Arrival order is unspecified.
  const second = await login('counter2');
  const submit = (cookie, client_token) =>
    call('orders', cookie, {...draft, client_token}, [200, 201]);
  const pair = async (left, right) => {
    const replies = await Promise.all([submit(staff, left), submit(second, right)]);
    return replies.sort((a,b) => a.status - b.status);
  };
  const checkTickets = id => assert.deepEqual(
    query.all(id).map(r => [r.section,r.lines,r.pieces,r.order_state]),
    [['bread',1,5,'open'],['cakes',1,1,'open'],['tarts',1,1,'open']]
  );
  const count = () => db.prepare('SELECT COUNT(*) AS n FROM orders').get().n;
  const before = count();
  const [repeat, created] = await pair('shared-2', 'shared-2');
  assert.deepEqual([repeat.status, created.status], [200,201]);
  assert.equal(repeat.body.duplicate, true);
  assert.equal(created.body.duplicate, false);
  assert.equal(repeat.body.order.id, created.body.order.id);
  assert.equal(count(), before + 1);
  checkTickets(created.body.order.id);
  console.log('PASS   Two sessions, same token. One new order and one set of tickets.');

  const distinct = await pair('left-3', 'right-4');
  assert.deepEqual(distinct.map(r => r.status), [201,201]);
  assert.equal(count(), before + 3);
  const ids = distinct.map(r => r.body.order.id);
  assert.equal(new Set([created.body.order.id, ...ids]).size, 3);
  ids.forEach(checkTickets);
  console.log('PASS   Identical baskets, different tokens. Two orders with separate tickets.');
  // Identical symptoms at the tablet, different states in the bakery database.
  for (const committed of [false,true]) {
    const payload = {...draft, client_token:committed ? 'lost-after' : 'lost-before'};
    const beforeDrop = count();
    const forward = body => call('orders', staff, body, 201);
    const observed = await interruptOrder(payload, committed ? forward : null);
    assert.equal(count(), beforeDrop + Number(committed));
    if (committed) checkTickets(observed.order.id);

    const recovered = await call('orders', staff, payload, committed ? 200 : 201);
    assert.equal(recovered.duplicate, committed);
    const id = recovered.order.id;
    if (committed) assert.equal(id, observed.order.id);
    assert.equal(count(), beforeDrop + 1);
    checkTickets(id);
    const payments = db.prepare('SELECT amount_cents FROM payments WHERE order_id=?').all(id);
    assert.ok(recovered.order.total_cents > 0);
    assert.deepEqual(payments.map(p => p.amount_cents), [recovered.order.total_cents]);
    console.log('PASS   Connection lost ' + (committed ? 'after commit, retry 200' : 'before forwarding, retry 201') +
                '. One order, three tickets, one payment record.');
  }

  // A retry acknowledges the original create. It cannot apply a corrected inscription.
  const beforeEdit = count();
  const original = {...draft, client_token:'inscription-5'};
  const {order: saved} = await call('orders', staff, original, 201);
  const path = 'orders/' + saved.id;
  const cakeId = draft.items[0].product_id;
  const changeMessage = instructions => ({
    ...original, revision:saved.revision,
    items:original.items.map(item => item.product_id === cakeId ? {...item, instructions} : item)
  });
  const correction = changeMessage('Bonne fête, Léa !');
  const inscription = current => current.items.find(item => item.product_id === cakeId).instructions;
  const stationText = () => db.prepare(`SELECT i.instructions FROM tasks t
    JOIN departments d ON d.id=t.department_id
    JOIN task_items ti ON ti.task_id=t.id JOIN order_items i ON i.id=ti.item_id
    WHERE t.order_id=? AND i.order_id=t.order_id AND d.slug='cakes' AND t.status<>'canceled'`)
    .all(saved.id).map(row => row.instructions);

  const baker = await login('cakes');
  async function verifyCake(expected) {
    assert.deepEqual(stationText(), [expected]);
    const {tasks} = await call('departments/cakes/tasks', baker);
    const tickets = tasks.filter(task => task.order_id === saved.id && task.status !== 'canceled');
    assert.equal(tickets.length, 1);
    assert.deepEqual(tickets[0].items.map(item => item.instructions), [expected]);
  }

  await verifyCake('Happy Birthday');
  const replayed = await call('orders', second, correction);
  assert.equal(replayed.duplicate, true);
  assert.equal(replayed.order.id, saved.id);
  assert.equal(replayed.order.revision, saved.revision);
  assert.equal(inscription(replayed.order), 'Happy Birthday');
  await verifyCake('Happy Birthday');

  const edit = await call(path, second, correction, 200, 'PUT');
  assert.equal(edit.changed, true);
  assert.equal(edit.order.revision, saved.revision + 1);
  assert.equal(inscription(edit.order), 'Bonne fête, Léa !');
  await verifyCake('Bonne fête, Léa !');

  // The other tablet still has the original revision. Reload instead of overwriting.
  await call(path, staff, changeMessage('Happy Birthday, Lee'), 409, 'PUT');
  const {order: refreshed} = await call(path, staff);
  assert.equal(refreshed.revision, edit.order.revision);
  assert.equal(inscription(refreshed), 'Bonne fête, Léa !');
  await verifyCake('Bonne fête, Léa !');
  assert.equal(count(), beforeEdit + 1);
  checkTickets(saved.id);
  const receipts = db.prepare('SELECT amount_cents FROM payments WHERE order_id=?').all(saved.id);
  assert.deepEqual(receipts.map(row => row.amount_cents), [saved.total_cents]);
  console.log('PASS   Duplicate POST kept the original inscription. PUT updated Cakes. Stale PUT returned 409 without overwriting it.');

  // Only synthetic data. Undo every change before checking the next fault.
  const diff = db.prepare(await readFile(new URL('../sql/routing-diff.sql',import.meta.url),'utf8'));
  const [id, control] = ids;
  const findings = key => diff.all(key).map(r=>[r.finding,r.item_id,r.section]);
  const station = db.prepare(`SELECT t.id AS task, t.department_id, i.id AS item, i.product_id
    FROM tasks t JOIN departments d ON d.id=t.department_id
    JOIN task_items ti ON ti.task_id=t.id JOIN order_items i ON i.id=ti.item_id
    WHERE t.order_id=? AND d.slug=?`);
  const cake = station.get(id,'cakes'), tart = station.get(id,'tarts');
  function simulate(change, {checkControl=true}={}) {
    db.exec('SAVEPOINT fixture');
    try {
      change();
      if (checkControl) assert.deepEqual(findings(control),[]);
    } finally {
      db.exec('ROLLBACK TO fixture; RELEASE fixture');
    }
    assert.deepEqual(findings(id),[]);
    assert.deepEqual(findings(control),[]);
  }
  const link = db.prepare('INSERT INTO task_items(task_id,item_id) VALUES (?,?)');
  assert.deepEqual(findings(id),[]);
  simulate(()=>{
    db.prepare('DELETE FROM task_items WHERE task_id IN (?,?)').run(cake.task,tart.task);
    link.run(cake.task,tart.item);
    link.run(tart.task,cake.item);
    checkTickets(id); // All three totals still look correct.
    const issues = findings(id);
    assert.equal(issues.length,4);
    for(const [line,from,to] of [[cake,'cakes','tarts'],[tart,'tarts','cakes']]){
      assert.deepEqual(issues.filter(row=>row[1]===line.item),[
        ['missing',line.item,from],['unexpected',line.item,to]
      ]);
    }
  });
  simulate(()=>{
    db.prepare("UPDATE tasks SET status='canceled' WHERE id=?").run(cake.task);
    assert.deepEqual(findings(id),[['missing',cake.item,'cakes']]);
  });
  // A line still on its correct ticket can also appear on another open order.
  const otherCake = station.get(control,'cakes');
  const trace = key => diff.all(key).map(r=>[r.finding,r.item_id,r.section,r.related_order_id]);
  simulate(()=>{
    link.run(tart.task,otherCake.item);
    assert.deepEqual(findings(control),[['on_other_order',otherCake.item,'tarts']]);
    assert.deepEqual(trace(control),[['on_other_order',otherCake.item,'tarts',id]]);
    assert.deepEqual(trace(id),[['unexpected',otherCake.item,'tarts',control]]);
    db.prepare("UPDATE tasks SET status='canceled' WHERE id=?").run(tart.task);
    assert.deepEqual(findings(control),[]);
    assert.deepEqual(trace(id),[['missing',tart.item,'tarts',null]]);
  },{checkControl:false});
  simulate(()=>{
    db.prepare('DELETE FROM task_items WHERE task_id=? AND item_id=?').run(otherCake.task,otherCake.item);
    link.run(cake.task,otherCake.item);
    assert.deepEqual(trace(control),[
      ['missing',otherCake.item,'cakes',null],
      ['on_other_order',otherCake.item,'cakes',id]
    ]);
    db.prepare("UPDATE orders SET status='collected' WHERE id=?").run(id);
    assert.deepEqual(trace(control),[['missing',otherCake.item,'cakes',null]]);
    assert.deepEqual(trace(id),[]);
  },{checkControl:false});
  // Catalog edits affect both orders until the savepoint rolls back.
  simulate(()=>{
    db.prepare('INSERT INTO product_departments(product_id,department_id) VALUES (?,?)')
      .run(cake.product_id,tart.department_id);
    assert.deepEqual(findings(id),[['missing',cake.item,'tarts']]);
    link.run(tart.task,cake.item);
    assert.deepEqual(findings(id),[]);
  },{checkControl:false});
  simulate(()=>{
    db.prepare('DELETE FROM product_departments WHERE product_id=?').run(cake.product_id);
    db.prepare('DELETE FROM task_items WHERE item_id=?').run(cake.item);
    assert.deepEqual(findings(id),[['unmapped',cake.item,null]]);
  },{checkControl:false});
  console.log('PASS   Multiple valid stations accepted. Missing catalog assignment detected.');
  console.log('PASS   Equal-count swap and canceled ticket detected. Cross-order link traced from either order.');
} finally {
  server.closeAllConnections();
  await new Promise(done => server.close(done));
  db.close();
}
