// Regression tests for deploy/mail-config-guard.sh, run against a fake `az` on PATH.
// Read-only by construction: nothing here talks to Azure.
'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const GUARD = path.resolve(__dirname, '..', '..', 'deploy', 'mail-config-guard.sh');

// Fake az: `containerapp show -n <svc> --query <q> -o tsv`.
//   FAKE_<SVC>_MISSING=1            → ResourceNotFound
//   FAKE_<SVC>_<VAR>=<value>        → live env value (unset → empty output, like az for null)
//   FAKE_WARN=1                     → az-extension WARNING lines on stderr for every call
//   FAKE_FAIL=show|env              → that call fails with a non-not-found error
//   FAKE_MULTILINE=1                → env query prints two lines
const FAKE_AZ = `#!/usr/bin/env bash
svc=""; query=""
while [ $# -gt 0 ]; do
  case "$1" in -n) svc="$2"; shift;; --query) query="$2"; shift;; esac; shift
done
key="$(printf '%s' "$svc" | tr 'a-z-' 'A-Z_')"
if [ "\${FAKE_WARN:-0}" = 1 ]; then
  echo "WARNING: The command requires the extension containerapp. It will be installed first." >&2
  echo "WARNING: This command is in preview and under development." >&2
fi
missing="FAKE_\${key}_MISSING"
if [ "\${!missing:-0}" = 1 ]; then
  echo "ERROR: (ResourceNotFound) The Resource '$svc' was not found." >&2; exit 3
fi
if [ "$query" = name ]; then
  [ "\${FAKE_FAIL:-}" = show ] && { echo "ERROR: Please run 'az login' to setup account." >&2; exit 1; }
  echo "$svc"; exit 0
fi
[ "\${FAKE_FAIL:-}" = env ] && { echo "ERROR: (AuthorizationFailed) not authorized" >&2; exit 1; }
var="$(printf '%s' "$query" | sed -nE "s/.*name=='([A-Z_]+)'.*/\\\\1/p")"
[ "\${FAKE_MULTILINE:-0}" = 1 ] && { printf 'graph\\nnull\\n'; exit 0; }
val="FAKE_\${key}_\${var}"
[ -n "\${!val:-}" ] && printf '%s\\n' "\${!val}"
exit 0
`;

const BIRTHDAY_LIVE = {
  FAKE_BIRTHDAY_API_MAIL_TRANSPORT: 'graph',
  FAKE_BIRTHDAY_API_MAIL_POLICY: 'internal_allowlist',
  FAKE_BIRTHDAY_API_MAIL_SHARED_MAILBOX: 'sender@example.com',
};
const PARAMS_MATCH = `
param birthdayMailTransport = 'graph'
param birthdayMailPolicy = 'internal_allowlist'
param birthdayMailSharedMailbox = 'sender@example.com'
`;

function run({ env = {}, params = PARAMS_MATCH } = {}) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mail-guard-'));
  const bin = path.join(dir, 'bin');
  fs.mkdirSync(bin);
  fs.writeFileSync(path.join(bin, 'az'), FAKE_AZ, { mode: 0o755 });
  const paramFile = path.join(dir, 'main.test.bicepparam');
  fs.writeFileSync(paramFile, params);
  const r = spawnSync('bash', [GUARD, 'rg-test', paramFile], {
    encoding: 'utf8',
    env: { PATH: `${bin}:${process.env.PATH}`, HOME: dir, ...env },
  });
  fs.rmSync(dir, { recursive: true, force: true });
  return { code: r.status, out: r.stdout, err: r.stderr };
}

test('matching configuration passes', () => {
  const r = run({ env: BIRTHDAY_LIVE });
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /birthday-api: mail configuration unchanged \(transport='graph'\)/);
  assert.match(r.out, /platform-api: mail configuration unchanged \(transport='<unset>'\)/);
});

test('Azure CLI WARNING lines on stderr are not mistaken for drift (regression)', () => {
  const r = run({ env: { ...BIRTHDAY_LIVE, FAKE_WARN: '1' } });
  assert.equal(r.code, 0, r.err);
  assert.doesNotMatch(r.err, /would become/);
});

test('genuine drift stops the deployment', () => {
  const r = run({ env: { ...BIRTHDAY_LIVE, FAKE_BIRTHDAY_API_MAIL_TRANSPORT: 'null' } });
  assert.equal(r.code, 1);
  assert.match(r.err, /birthday-api MAIL_TRANSPORT: live='null' would become 'graph'/);
  assert.match(r.err, /Stopping/);
});

test('genuine drift is still caught when warnings are present', () => {
  const r = run({ env: { ...BIRTHDAY_LIVE, FAKE_WARN: '1', FAKE_BIRTHDAY_API_MAIL_POLICY: 'open' } });
  assert.equal(r.code, 1);
  assert.match(r.err, /birthday-api MAIL_POLICY: live='open' would become 'internal_allowlist'/);
});

test('turning mail off is drift too (live set, param empty)', () => {
  const r = run({ env: BIRTHDAY_LIVE, params: '' });
  assert.equal(r.code, 1);
  assert.match(r.err, /birthday-api MAIL_TRANSPORT: live='graph' would become '<unset>'/);
});

test('az failure on the resource check fails closed', () => {
  const r = run({ env: { ...BIRTHDAY_LIVE, FAKE_WARN: '1', FAKE_FAIL: 'show' } });
  assert.equal(r.code, 1);
  assert.match(r.err, /cannot read birthday-api from Azure \(ERROR: Please run 'az login'/);
});

test('az failure reading an env value fails closed, reporting the error not the warning', () => {
  const r = run({ env: { ...BIRTHDAY_LIVE, FAKE_WARN: '1', FAKE_FAIL: 'env' } });
  assert.equal(r.code, 1);
  assert.match(r.err, /cannot read birthday-api MAIL_TRANSPORT from Azure \(ERROR: \(AuthorizationFailed\)/);
});

test('malformed (multi-line) result fails closed', () => {
  const r = run({ env: { ...BIRTHDAY_LIVE, FAKE_MULTILINE: '1' } });
  assert.equal(r.code, 1);
  assert.match(r.err, /malformed az result/);
});

test('a service that is not deployed is skipped, not treated as a failure', () => {
  const r = run({ env: { ...BIRTHDAY_LIVE, FAKE_PLATFORM_API_MISSING: '1' } });
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /platform-api: not deployed yet/);
});

test('Birthday and platform-api are protected independently', () => {
  const platformDrift = run({ env: { ...BIRTHDAY_LIVE, FAKE_PLATFORM_API_MAIL_TRANSPORT: 'graph' } });
  assert.equal(platformDrift.code, 1);
  assert.match(platformDrift.err, /platform-api MAIL_TRANSPORT: live='graph' would become '<unset>'/);
  assert.doesNotMatch(platformDrift.err, /birthday-api MAIL_/);
  assert.match(platformDrift.out, /birthday-api: mail configuration unchanged/);

  const birthdayDrift = run({ env: { ...BIRTHDAY_LIVE, FAKE_BIRTHDAY_API_MAIL_SHARED_MAILBOX: 'other@example.com' } });
  assert.equal(birthdayDrift.code, 1);
  assert.doesNotMatch(birthdayDrift.err, /platform-api MAIL_/);
  assert.match(birthdayDrift.out, /platform-api: mail configuration unchanged/);
});

test('the explicit ALLOW_MAIL_CONFIG_CHANGE=1 override is unchanged', () => {
  const r = run({ env: { ...BIRTHDAY_LIVE, FAKE_BIRTHDAY_API_MAIL_TRANSPORT: 'null', ALLOW_MAIL_CONFIG_CHANGE: '1' } });
  assert.equal(r.code, 0);
  assert.match(r.out, /ALLOW_MAIL_CONFIG_CHANGE=1: proceeding/);
});

test('enabling platform-api Graph (live unset, params graph) is reported, not silently applied', () => {
  const params = `${PARAMS_MATCH}
param platformMailTransport = 'graph'
param platformMailPolicy = 'internal_allowlist'
param platformMailSharedMailbox = 'sender@example.com'
`;
  const r = run({ env: BIRTHDAY_LIVE, params });
  assert.equal(r.code, 1);
  assert.match(r.err, /platform-api MAIL_TRANSPORT: live='<unset>' would become 'graph'/);
  assert.match(r.err, /platform-api MAIL_POLICY: live='<unset>' would become 'internal_allowlist'/);
  assert.match(r.err, /platform-api MAIL_SHARED_MAILBOX: live='<unset>' would become 'sender@example.com'/);
  assert.match(r.out, /birthday-api: mail configuration unchanged/);

  const applied = run({ env: { ...BIRTHDAY_LIVE, FAKE_PLATFORM_API_MAIL_TRANSPORT: 'graph',
    FAKE_PLATFORM_API_MAIL_POLICY: 'internal_allowlist', FAKE_PLATFORM_API_MAIL_SHARED_MAILBOX: 'sender@example.com' }, params });
  assert.equal(applied.code, 0);
  assert.match(applied.out, /platform-api: mail configuration unchanged \(transport='graph'\)/);
});

// Services with an env allowlist are read from the guard's own table, so these tests hold for
// whichever modules are installed and name none of them.
const ROWS = [...fs.readFileSync(GUARD, 'utf8').matchAll(/^ {2}"([a-z-]+\|[^"]*)"$/gm)]
  .map((m) => m[1].split('|'))
  .map(([svc, transport, policy, mailbox, allowlist]) => ({ svc, transport, policy, mailbox, allowlist }));

test('every allowlist parameter in main.bicep is compared by the guard', () => {
  const bicep = fs.readFileSync(path.resolve(__dirname, '..', '..', 'deploy', 'bicep', 'main.bicep'), 'utf8');
  const declared = [...bicep.matchAll(/^param (\w+MailAllowlist) string/gm)].map((m) => m[1]).sort();
  assert.ok(ROWS.length > 0, 'guard service table not found');
  assert.deepEqual(ROWS.map((r) => r.allowlist).filter(Boolean).sort(), declared);
});

for (const row of ROWS.filter((r) => r.allowlist)) {
  const prefix = `FAKE_${row.svc.toUpperCase().replaceAll('-', '_')}`;
  const live = {
    ...BIRTHDAY_LIVE,
    [`${prefix}_MAIL_TRANSPORT`]: 'graph',
    [`${prefix}_MAIL_POLICY`]: 'internal_allowlist',
    [`${prefix}_MAIL_SHARED_MAILBOX`]: 'sender@example.com',
  };
  const withAllowlist = (value) => ({ ...live, [`${prefix}_MAIL_ALLOWLIST`]: value });
  const params = (allowlist) => `${PARAMS_MATCH}
param ${row.transport} = 'graph'
param ${row.policy} = 'internal_allowlist'
param ${row.mailbox} = 'sender@example.com'
param ${row.allowlist} = '${allowlist}'
`;
  const drift = (from, to) => `${row.svc} MAIL_ALLOWLIST: live='${from}' would become '${to}'`;

  test(`${row.svc}: an allowlist that matches live passes, empty or not`, () => {
    for (const [env, value] of [[live, ''], [withAllowlist('tester@example.com'), 'tester@example.com']]) {
      const r = run({ env, params: params(value) });
      assert.equal(r.code, 0, r.err);
      assert.ok(r.out.includes(`${row.svc}: mail configuration unchanged`), r.out);
    }
  });

  test(`${row.svc}: a live allowlist the params would empty is drift`, () => {
    const r = run({ env: withAllowlist('@example.com'), params: params('') });
    assert.equal(r.code, 1);
    assert.ok(r.err.includes(drift('@example.com', '<unset>')), r.err);
  });

  test(`${row.svc}: widening a restricted allowlist to a domain is stopped`, () => {
    const fromEmpty = run({ env: live, params: params('@example.com') });
    assert.equal(fromEmpty.code, 1);
    assert.ok(fromEmpty.err.includes(drift('<unset>', '@example.com')), fromEmpty.err);

    const fromTester = run({ env: withAllowlist('tester@example.com'), params: params('@example.com') });
    assert.equal(fromTester.code, 1);
    assert.ok(fromTester.err.includes(drift('tester@example.com', '@example.com')), fromTester.err);
  });

  test(`${row.svc}: with no transport parameter, a leftover live allowlist is drift`, () => {
    const env = { ...BIRTHDAY_LIVE, [`${prefix}_MAIL_ALLOWLIST`]: '@example.com' };
    const r = run({ env, params: `${PARAMS_MATCH}\nparam ${row.allowlist} = '@example.com'\n` });
    assert.equal(r.code, 1);
    assert.ok(r.err.includes(drift('@example.com', '<unset>')), r.err);
  });

  test(`${row.svc}: an unreadable value fails closed`, () => {
    const others = Object.fromEntries(ROWS.filter((r) => r.svc !== row.svc)
      .map((r) => [`FAKE_${r.svc.toUpperCase().replaceAll('-', '_')}_MISSING`, '1']));
    const r = run({ env: { ...live, ...others, FAKE_FAIL: 'env' }, params: params('') });
    assert.equal(r.code, 1);
    assert.ok(r.err.includes(`cannot read ${row.svc} MAIL_TRANSPORT from Azure`), r.err);
  });
}
