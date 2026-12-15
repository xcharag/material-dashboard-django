// Boots Django against a throwaway SQLite DB filled by `seed_demo`.
// SQLITE_PATH makes settings.py ignore DB_ENGINE, so the real database in
// .env is never touched.
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, rmSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..', '..');
const tmp = path.join(here, '.tmp');
const port = process.env.TEST_PORT || '8765';

const venvPython = process.platform === 'win32'
  ? path.join(root, 'venv', 'Scripts', 'python.exe')
  : path.join(root, 'venv', 'bin', 'python');
const python = process.env.PYTHON || (existsSync(venvPython) ? venvPython : 'python');

// The SQLite file lives in the OS temp folder: inside the repo, SQLite commits
// stalled indefinitely while Playwright was running.
const dbDir = path.join(os.tmpdir(), `ceredb-responsive-${port}`);

for (const dir of [tmp, dbDir]) {
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
}

const env = {
  ...process.env,
  SQLITE_PATH: path.join(dbDir, 'test.sqlite3'),
  DB_ENGINE: '',
  DEBUG: 'True',
  OPENAI_API_KEY: 'disabled-in-tests',
};

// Output is captured rather than inherited: Playwright's webServer pipes are
// not always drained, and a child blocked on a full pipe hangs the whole run.
function run(args) {
  const r = spawnSync(python, ['manage.py', ...args], {
    cwd: root, env, stdio: ['ignore', 'pipe', 'pipe'], encoding: 'utf-8',
  });
  if (r.status !== 0) {
    console.error(`manage.py ${args[0]} failed:\n${r.stdout}\n${r.stderr}`);
    process.exit(r.status ?? 1);
  }
}

run(['migrate', '--noinput', '-v', '0']);
run(['seed_demo', '--fixtures-out', path.join(tmp, 'fixtures.json')]);

const server = spawn(python, ['manage.py', 'runserver', `127.0.0.1:${port}`, '--noreload'], {
  cwd: root, env, stdio: ['ignore', 'ignore', 'pipe'],
});

// runserver logs every request; only surface server errors and tracebacks.
const SERVER_ERROR = /" 5\d\d \d+$|Internal Server Error|Exception/;
let inTraceback = false;
server.stderr.setEncoding('utf-8');
server.stderr.on('data', (chunk) => {
  for (const line of chunk.split(/\r?\n/)) {
    if (line.startsWith('Traceback')) inTraceback = true;
    if (inTraceback || SERVER_ERROR.test(line)) console.error(line);
    if (inTraceback && line && !line.startsWith(' ') && !line.startsWith('Traceback')) inTraceback = false;
  }
});

const stop = () => server.kill();
process.on('SIGINT', stop);
process.on('SIGTERM', stop);
process.on('exit', stop);
server.on('exit', (code) => process.exit(code ?? 0));
