'use strict';

/*
 * OS Workbench - local server
 * Serves the browser interface and runs the compiled C programs.
 * It uses only Node.js built-in modules, so no npm install is needed.
 */
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn, execFileSync } = require('child_process');

const ROOT = __dirname;
const PUBLIC = path.join(ROOT, 'public');
const BIN = path.join(ROOT, 'bin');
const PORT = Number(process.env.PORT) || 3000;

/* Build the C programs once if the binaries are missing. */
try {
  const needed = [
    'p1_process_calls', 'p2_cpu_scheduling', 'p3_producer_consumer', 'p4_ipc_fifo',
    'p5_bankers', 'p6_memory_allocation', 'p7_page_replacement', 'p8_file_organization',
    'p9_linked_allocation', 'p10_disk_scan'
  ];
  if (needed.some((name) => !fs.existsSync(path.join(BIN, name)))) {
    execFileSync('make', ['-s'], { cwd: ROOT, stdio: 'inherit' });
  }
} catch (err) {
  console.error('Could not build the C programs. Run "make" in the project folder.');
}

function fail(message) {
  const err = new Error(message);
  err.status = 400;
  throw err;
}

function asInt(value, min, max, name) {
  const n = Number(value);
  if (!Number.isInteger(n) || n < min || n > max) {
    fail(`${name} must be a whole number from ${min} to ${max}.`);
  }
  return n;
}

function asList(value, name) {
  if (!Array.isArray(value)) fail(`${name} must be a list.`);
  return value;
}

function asIntList(value, min, max, name, minLen, maxLen) {
  const list = asList(value, name).map((v, i) => asInt(v, min, max, `${name} item ${i + 1}`));
  if (list.length < minLen || list.length > maxLen) {
    fail(`${name} must contain ${minLen} to ${maxLen} values.`);
  }
  return list;
}

function cleanName(value, name, maxLen, allowSlash) {
  if (typeof value !== 'string') fail(`${name} must be text.`);
  const s = value.trim();
  const pattern = allowSlash ? /^[A-Za-z0-9._\- /]+$/ : /^[A-Za-z0-9._\- ]+$/;
  if (s.length < 1 || s.length > maxLen || !pattern.test(s)) {
    fail(`${name} must be 1-${maxLen} letters, digits, spaces, dots, underscores or hyphens.`);
  }
  return s;
}

function buildInput(module, body) {
  switch (module) {
    case 'p1':
      return { bin: 'p1_process_calls', args: [], input: '' };

    case 'p2': {
      const algorithm = String(body.algorithm || '');
      if (!['fcfs', 'sjf', 'priority', 'rr'].includes(algorithm)) fail('Choose a valid scheduling algorithm.');
      const procs = asList(body.processes, 'Processes');
      if (procs.length < 1 || procs.length > 8) fail('Add between 1 and 8 processes.');
      const quantum = algorithm === 'rr' ? asInt(body.quantum, 1, 10, 'Time quantum') : 0;
      const seen = new Set();
      const rows = procs.map((p, i) => {
        const id = `P${i + 1}`;
        if (seen.has(id)) fail('Duplicate process.');
        seen.add(id);
        return {
          id,
          arrival: asInt(p.arrival, 0, 99, `${id} arrival time`),
          burst: asInt(p.burst, 1, 30, `${id} burst time`),
          priority: asInt(p.priority, 1, 20, `${id} priority`),
        };
      });
      const input = [algorithm, String(quantum), String(rows.length), ...rows.map((p) => `${p.id} ${p.arrival} ${p.burst} ${p.priority}`)].join('\n') + '\n';
      return { bin: 'p2_cpu_scheduling', args: [], input };
    }

    case 'p3': {
      const capacity = asInt(body.capacity, 1, 8, 'Buffer capacity');
      const items = asInt(body.items, 1, 20, 'Number of items');
      const producerDelay = asInt(body.producerDelay, 0, 1000, 'Producer delay');
      const consumerDelay = asInt(body.consumerDelay, 0, 1000, 'Consumer delay');
      return { bin: 'p3_producer_consumer', args: [], input: `${capacity} ${items} ${producerDelay} ${consumerDelay}\n` };
    }

    case 'p4': {
      const messages = asList(body.messages, 'Messages').map((m, i) => {
        if (typeof m !== 'string') fail(`Message ${i + 1} must be text.`);
        const s = m.trim();
        if (s.length < 1 || s.length > 120) fail(`Message ${i + 1} must contain 1-120 characters.`);
        if (/[\r\n]/.test(s)) fail(`Message ${i + 1} must be on one line.`);
        return s;
      });
      if (messages.length < 1 || messages.length > 8) fail('Add between 1 and 8 messages.');
      return { bin: 'p4_ipc_fifo', args: [], input: `${messages.length}\n${messages.join('\n')}\n` };
    }

    case 'p5': {
      const allocation = asList(body.allocation, 'Allocation matrix');
      const max = asList(body.max, 'Maximum matrix');
      const available = asList(body.available, 'Available vector');
      const n = allocation.length;
      const m = available.length;
      if (n < 1 || n > 8) fail('Use between 1 and 8 processes.');
      if (m < 1 || m > 5) fail('Use between 1 and 5 resource types.');
      if (max.length !== n) fail('The maximum matrix must have one row for each process.');
      const allocRows = allocation.map((row, i) => {
        if (!Array.isArray(row) || row.length !== m) fail(`Allocation row ${i + 1} must have ${m} values.`);
        return row.map((v, j) => asInt(v, 0, 99, `Allocation P${i + 1} R${j + 1}`));
      });
      const maxRows = max.map((row, i) => {
        if (!Array.isArray(row) || row.length !== m) fail(`Maximum row ${i + 1} must have ${m} values.`);
        return row.map((v, j) => asInt(v, 0, 99, `Maximum P${i + 1} R${j + 1}`));
      });
      const avail = available.map((v, j) => asInt(v, 0, 99, `Available R${j + 1}`));
      const lines = [n, m];
      allocRows.forEach((r) => lines.push(r.join(' ')));
      maxRows.forEach((r) => lines.push(r.join(' ')));
      lines.push(avail.join(' '));
      return { bin: 'p5_bankers', args: [], input: lines.join('\n') + '\n' };
    }

    case 'p6': {
      const algorithm = String(body.algorithm || '');
      if (!['first', 'best', 'worst'].includes(algorithm)) fail('Choose first, best or worst fit.');
      const blocks = asIntList(body.blocks, 1, 5000, 'Memory blocks', 1, 8);
      const processes = asIntList(body.processes, 1, 5000, 'Process sizes', 1, 10);
      return {
        bin: 'p6_memory_allocation', args: [],
        input: `${algorithm}\n${blocks.length} ${blocks.join(' ')}\n${processes.length} ${processes.join(' ')}\n`,
      };
    }

    case 'p7': {
      const algorithm = String(body.algorithm || '');
      if (!['fifo', 'lru'].includes(algorithm)) fail('Choose FIFO or LRU.');
      const frameCount = asInt(body.frames, 1, 6, 'Frame count');
      const references = asIntList(body.references, 0, 99, 'Page references', 1, 24);
      return {
        bin: 'p7_page_replacement', args: [],
        input: `${algorithm}\n${frameCount}\n${references.length}\n${references.join(' ')}\n`,
      };
    }

    case 'p8': {
      const mode = String(body.mode || '');
      if (!['single', 'two'].includes(mode)) fail('Choose single-level or two-level.');
      const query = cleanName(body.query, 'Search query', 48, true);
      if (mode === 'single') {
        const files = asList(body.files, 'Files').map((f, i) => cleanName(f, `File ${i + 1}`, 32, false));
        if (files.length < 1 || files.length > 8) fail('Add between 1 and 8 files.');
        if (new Set(files.map((f) => f.toLowerCase())).size !== files.length) fail('File names must be unique (ignoring upper/lower case).');
        return { bin: 'p8_file_organization', args: [], input: `${mode}\n${files.length}\n${files.join('\n')}\n${query}\n` };
      }
      const directories = asList(body.directories, 'Directories');
      if (directories.length < 1 || directories.length > 5) fail('Add between 1 and 5 directories.');
      const dirNames = new Set();
      const lines = [mode, String(directories.length)];
      let total = 0;
      directories.forEach((dir, i) => {
        const dname = cleanName(dir && dir.name, `Directory ${i + 1} name`, 20, false);
        const key = dname.toLowerCase();
        if (dirNames.has(key)) fail('Directory names must be unique.');
        dirNames.add(key);
        const files = asList(dir.files || [], `Files in ${dname}`).map((f, k) => cleanName(f, `File ${k + 1} in ${dname}`, 32, false));
        if (files.length > 8) fail(`Directory ${dname} can hold at most 8 files.`);
        total += files.length;
        if (total > 20) fail('Use at most 20 files in total.');
        const lower = new Set(files.map((f) => f.toLowerCase()));
        if (lower.size !== files.length) fail(`File names in ${dname} must be unique.`);
        lines.push(dname, String(files.length), ...files);
      });
      lines.push(query);
      return { bin: 'p8_file_organization', args: [], input: lines.join('\n') + '\n' };
    }

    case 'p9': {
      const totalBlocks = asInt(body.blocks, 6, 24, 'Disk blocks');
      const files = asList(body.files, 'Files');
      if (files.length < 1 || files.length > 6) fail('Add between 1 and 6 files.');
      const names = new Set();
      const rows = files.map((f, i) => {
        const name = cleanName(f && f.name, `File ${i + 1} name`, 20, false);
        if (names.has(name.toLowerCase())) fail('File names must be unique.');
        names.add(name.toLowerCase());
        const length = asInt(f.length, 1, 24, `Length of ${name}`);
        return `${name} ${length}`;
      });
      return { bin: 'p9_linked_allocation', args: [], input: `${totalBlocks}\n${rows.length}\n${rows.join('\n')}\n` };
    }

    case 'p10': {
      const maxCylinder = asInt(body.maxCylinder, 50, 999, 'Maximum cylinder');
      const head = asInt(body.head, 0, maxCylinder, 'Initial head position');
      const direction = String(body.direction || '');
      if (!['up', 'down'].includes(direction)) fail('Choose up or down.');
      const requests = asIntList(body.requests, 0, maxCylinder, 'Requests', 1, 12);
      return {
        bin: 'p10_disk_scan', args: [],
        input: `${maxCylinder}\n${head}\n${direction}\n${requests.length}\n${requests.join(' ')}\n`,
      };
    }

    default:
      fail('Unknown module.');
  }
}

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.ttf': 'font/ttf',
  '.ico': 'image/x-icon',
};

function sendJson(res, status, data) {
  const payload = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(payload),
    'Cache-Control': 'no-store',
  });
  res.end(payload);
}

function serveStatic(req, res, pathname) {
  const relative = pathname === '/' ? '/index.html' : pathname;
  const filePath = path.normalize(path.join(PUBLIC, relative));
  if (!filePath.startsWith(PUBLIC + path.sep) && filePath !== PUBLIC) {
    res.writeHead(403);
    res.end('Forbidden');
    return;
  }
  fs.readFile(filePath, (err, data) => {
    if (err) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Not found');
      return;
    }
    const ext = path.extname(filePath).toLowerCase();
    res.writeHead(200, {
      'Content-Type': MIME[ext] || 'application/octet-stream',
      'Content-Length': data.length,
      'Cache-Control': 'no-cache',
    });
    res.end(data);
  });
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://localhost');
  const pathname = decodeURIComponent(url.pathname);

  if (req.method === 'GET' && pathname === '/api/health') {
    sendJson(res, 200, { ok: true, service: 'os-workbench', time: new Date().toISOString() });
    return;
  }

  if (req.method === 'POST' && pathname.startsWith('/api/run/')) {
    const module = pathname.slice('/api/run/'.length);
    let raw = '';
    let tooLarge = false;
    req.on('data', (chunk) => {
      raw += chunk;
      if (raw.length > 100000) { tooLarge = true; req.destroy(); }
    });
    req.on('end', () => {
      if (tooLarge) return;
      let body;
      try {
        body = raw ? JSON.parse(raw) : {};
      } catch (e) {
        sendJson(res, 400, { error: 'The request body is not valid JSON.' });
        return;
      }
      let spec;
      try {
        spec = buildInput(module, body);
      } catch (err) {
        sendJson(res, err.status || 400, { error: err.message });
        return;
      }
      const binPath = path.join(BIN, spec.bin);
      const child = spawn(binPath, spec.args, { cwd: ROOT, stdio: ['pipe', 'pipe', 'pipe'] });
      let stdout = '';
      let stderr = '';
      let timedOut = false;
      let finished = false;
      const timer = setTimeout(() => {
        timedOut = true;
        child.kill('SIGKILL');
      }, 8000);

      const complete = (err) => {
        if (finished) return;
        finished = true;
        clearTimeout(timer);
        if (err || timedOut) {
          const msg = timedOut ? 'The program took too long and was stopped.' : 'The C program could not run. Check that it was compiled with "make".';
          console.error('C engine error:', err ? err.message : 'timeout', stderr.slice(0, 300));
          sendJson(res, 500, { error: msg });
          return;
        }
        let parsed;
        try {
          parsed = JSON.parse(stdout);
        } catch (e) {
          console.error('Bad output from', spec.bin, stdout.slice(0, 500));
          sendJson(res, 500, { error: 'The C program returned unexpected output.' });
          return;
        }
        if (parsed && parsed.error) {
          sendJson(res, 422, parsed);
          return;
        }
        sendJson(res, 200, parsed);
      };

      child.on('error', (err) => complete(err));
      child.on('close', (code) => complete(code === 0 ? null : new Error(`exit code ${code}`)));
      child.stdout.on('data', (chunk) => {
        stdout += chunk;
        if (stdout.length > 2 * 1024 * 1024) child.kill('SIGKILL');
      });
      child.stderr.on('data', (chunk) => { stderr += chunk; });
      child.stdin.on('error', () => {});
      child.stdin.end(spec.input);
    });
    return;
  }

  if (req.method === 'GET' || req.method === 'HEAD') {
    serveStatic(req, res, pathname);
    return;
  }

  res.writeHead(405, { 'Content-Type': 'text/plain; charset=utf-8' });
  res.end('Method not allowed');
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`OS Workbench is running at http://localhost:${PORT}`);
});
