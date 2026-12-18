import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import test from "node:test";

const require = createRequire(import.meta.url);
const parserRequire = createRequire(require.resolve("@typescript-eslint/typescript-estree"));

test("TypeScript parser resolves patched minimatch with working glob semantics", () => {
  const [major, minor, patch] = parserRequire("minimatch/package.json").version.split(".").map(Number);
  assert.ok(major > 11 || (major === 11 && (minor > 0 || patch >= 10)));
  const { minimatch } = parserRequire("minimatch");
  assert.equal(minimatch("app/page.tsx", "app/**/*.tsx"), true);
  assert.equal(minimatch("app/page.js", "app/**/*.tsx"), false);
  assert.equal(minimatch("app/page.tsx", "app/*.{ts,tsx}"), true);
});

test("escaping leading negation and comment markers matches literal names", () => {
  const { escape, minimatch } = parserRequire("minimatch");
  for (const literal of ["!secret.txt", "#notes.md"]) {
    for (const options of [{}, { windowsPathsNoEscape: true }]) {
      const pattern = escape(literal, options);
      assert.equal(minimatch(literal, pattern, options), true);
      assert.equal(minimatch("unrelated.txt", pattern, options), false);
    }
  }
});

test("legacy ESLint consumers retain their callable minimatch interface", () => {
  const eslintRequire = createRequire(require.resolve("eslint"));
  const legacy = eslintRequire("minimatch");
  assert.equal(typeof legacy, "function");
  assert.equal(legacy("app/page.tsx", "app/*.tsx"), true);
  assert.equal(legacy("app/page.js", "app/*.tsx"), false);
});

test("level-two glob preprocessing rejects amplification and deduplicates safely", () => {
  // Contain regressions in a memory- and time-bounded process.
  const child = spawnSync(process.execPath, ["--max-old-space-size=128", "-e", `
    const assert = require('node:assert/strict');
    const { createRequire } = require('node:module');
    const parserRequire = createRequire(require.resolve('@typescript-eslint/typescript-estree'));
    const { Minimatch } = parserRequire('minimatch');
    const options = { optimizationLevel: 2, braceExpandMax: 32 };
    // Patched versions fail closed rather than silently truncating expansions.
    assert.throws(
      () => new Minimatch('**/../a/b/'.repeat(20) + '*.ts', options),
      { name: 'RangeError', message: /too many patterns/ }
    );
    const matcher = new Minimatch('app/**/*.tsx', options);
    assert.equal(matcher.match('app/page.tsx'), true);
    assert.equal(matcher.match('app/page.js'), false);
    const large = Array.from({ length: 1001 }, (_, index) => ['dir' + index, '*.ts']);
    assert.deepEqual(matcher.secondPhasePreProcess([...large, large[0]]), large);
    assert.deepEqual(
      matcher.secondPhasePreProcess([['dir', '*'], ['dir', 'file.ts']]),
      [['dir', '*']]
    );
  `], { timeout: 10_000, maxBuffer: 65_536, encoding: "utf8" });
  assert.equal(child.error, undefined, child.error?.message);
  assert.equal(child.signal, null, `Child terminated with ${child.signal}`);
  assert.equal(child.status, 0, child.stderr);
});
