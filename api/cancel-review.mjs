// Recreate the former order-card payload in a disposable database, never a live store.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const root = resolve(process.argv[2] ?? '../bakery-orders');
const load = name => import(pathToFileURL(resolve(root, 'server', name + '.js')));
const {openDb, getSettings} = await load('db');
const {seedIfEmpty} = await load('seed');
const {createOrder, addPayment, getOrder} = await load('orders');
const {localNow, localDate, addDays} = await load('util');
const strings = JSON.parse(await readFile(resolve(root, 'public/app/strings.json'), 'utf8'));
const sql = await readFile(new URL('../sql/cancel-review.sql', import.meta.url), 'utf8');
const db = openDb(':memory:');
try {
  seedIfEmpty(db, {demoPasswords:true});
  const actor = db.prepare("SELECT id, name, role FROM employees WHERE username='counter1'").get();
  const product = db.prepare("SELECT id FROM products WHERE name='Baguette (Regular)'").get();
  const settings = getSettings(db);
  let day = addDays(localDate(localNow(settings.timezone)), 2);
  while (settings.closed_weekdays.includes(new Date(day + 'T12:00:00Z').getUTCDay())) {
    day = addDays(day, 1);
  }

  const counter = 'Paid at the counter';
  const record = (id, amount, method, note) => {
    addPayment(db, actor, id, {amount_cents:amount, method, note});
    return db.prepare('SELECT MAX(id) AS id FROM payments WHERE order_id=?').get(id).id;
  };
  function example(method, note=counter) {
    const {order} = createOrder(db, actor, {
      customer_name:'Training', customer_phone:'555-0142', pickup_at:day+'T10:00',
      items:[{product_id:product.id, qty:2}], payment_status:'unpaid'
    });
    const amount = order.balance_cents;
    const payment = record(order.id, amount, method, note);
    assert.equal(getOrder(db, order.id).balance_cents, 0);
    return {payment_id:payment, order_id:order.id, amount_cents:amount, method};
  }

  const expected = ['Cancel', ...Object.values(strings.Cancel)].map(label => example(label));
  const first = expected[0];
  // Keep the original visible even after a compensating entry on that order.
  record(first.order_id, -first.amount_cents, first.method, counter);
  assert.equal(getOrder(db, first.order_id).balance_cents, first.amount_cents);
  example('Cash');
  example('Cancel', 'Different entry path');
  const last = example('Cancel fee').payment_id;

  db.exec('PRAGMA query_only=ON');
  const query = db.prepare(sql);
  const review = (start, end) => query.all(start, end).map(row => ({...row}));
  assert.deepEqual(review(first.payment_id, last), expected);
  assert.deepEqual(review(first.payment_id, first.payment_id), [first]);
  assert.deepEqual(review(first.payment_id + 1, last), expected.slice(1));
  assert.deepEqual(review(expected.at(-1).payment_id + 1, last), []);
  console.log('PASS   Found all four localized cancel labels in fictional payments.');
  console.log('PASS   Preserved the corrected case and excluded adjustments, Cash and unrelated entries.');
} finally {
  db.close();
}
