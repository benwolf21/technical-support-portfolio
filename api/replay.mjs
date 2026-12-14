// Exercise the actual Bakery Orders routes against an isolated in-memory database.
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
async function call(path, cookie, data, expected = 200) {
  const response = await fetch(base + '/api/' + path, {
    method: data ? 'POST' : 'GET',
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
} finally {
  server.closeAllConnections();
  await new Promise(done => server.close(done));
  db.close();
}
