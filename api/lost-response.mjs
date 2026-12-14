// A one-request loopback relay. Only the test harness sees the upstream result.
// No timer decides whether the order was committed before the connection closed.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {once} from 'node:events';

export async function interruptOrder(draft, forward) {
  let upstream, failure, requests = 0;
  const relay = createServer(async (request, response) => {
    try {
      requests++;
      assert.equal(requests, 1);
      assert.equal(request.method, 'POST');
      assert.equal(request.url, '/api/orders');
      const chunks = [];
      for await (const chunk of request) chunks.push(chunk);
      const body = JSON.parse(Buffer.concat(chunks).toString('utf8'));
      assert.deepEqual(body, draft);
      if (forward) upstream = await forward(body);
    } catch (error) {
      failure = error;
    } finally {
      response.destroy();
    }
  });
  relay.listen(0, '127.0.0.1');
  await once(relay, 'listening');
  try {
    const url = 'http://127.0.0.1:' + relay.address().port + '/api/orders';
    await assert.rejects(fetch(url, {
      method: 'POST', body: JSON.stringify(draft),
      headers: {'content-type':'application/json'}, signal: AbortSignal.timeout(5000)
    }), error => ['UND_ERR_SOCKET','ECONNRESET'].includes(error.cause?.code));
    if (failure) throw failure;
    assert.equal(requests, 1);
    return upstream;
  } finally {
    relay.closeAllConnections();
    await new Promise(done => relay.close(done));
  }
}
