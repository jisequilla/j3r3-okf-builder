// check.mjs — Checks the commit override block of a pull request's body, the text release-please 17.6.0 reads in
// place of the squash commit, with the parser it pins.
//
// Usage:
//   node check.mjs               the pull request from PR_TITLE, PR_BODY, PR_NUMBER and PR_HEAD_REF
//   node check.mjs --stdin       one whole commit message from stdin (no pull request, so no override block)
//   node check.mjs --self-test   the table of ticket okf-6i3, rows 1 to 12b, run from inside this file
//
// GitHub re-wraps a pull request's body at 72 columns when it writes the squash commit, so no check of the body can
// know where a line of the commit will begin. release-please does not read the commit when the body holds a block:
// preprocessCommitMessage (src/commit.ts at v17.6.0) takes the text between BEGIN_COMMIT_OVERRIDE and
// END_COMMIT_OVERRIDE, trimmed, in place of the whole message when it is not empty. Pull-request mode therefore
// requires that block, requires its first line to be exactly `<title> (#<number>)`, and parses only the block, read
// in release-please's next step, splitMessages: each nested-commit block is a message of its own, and the rest is
// split at each blank line followed by a Conventional Commits type prefix. Each part is parsed on its own, and
// release-please drops each part that fails: no changelog line, no say in the version. The body outside the block is
// never read. release-please's own release pull request (head ref exactly
// `release-please--branches--main--components--okf-builder`) is not checked; any other head ref is.
// Exits 1 naming what is wrong: no block, a first line other than the expected one, or each part that fails with its
// first line and the line and column inside the override text; prints on stdout how many messages there are. Exits 2
// on a usage error.
import { parser } from "@conventional-commits/parser";
import { readFileSync, realpathSync } from "node:fs";
import { fileURLToPath } from "node:url";

const OVERRIDE = ["BEGIN_COMMIT_OVERRIDE", "END_COMMIT_OVERRIDE"];
const NESTED = ["BEGIN_NESTED_COMMIT", "END_NESTED_COMMIT"];
const RELEASE_REF = "release-please--branches--main--components--okf-builder";
const TYPE_SPLIT = /\r?\n\r?\n(?=(?:feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(?:\(.*?\))?: )/;
const FOOTER_HINT = "a line that begins with a word directly followed by `(` is read as a footer `token(scope)`: " +
  "start the line with other words, or put a space or `- ` first";
const HEADER_HINT = "the first line of a message must be `type(scope): subject` in Conventional Commits";

export function overrideText(body) {
  return (body.split(OVERRIDE[0])[1] || "").split(OVERRIDE[1])[0].trim();
}

export function splitMessages(message) {
  const parts = message.split(NESTED[0]);
  const messages = [parts.shift()];
  for (const part of parts) {
    const [newMessage, ...rest] = part.split(NESTED[1]);
    messages.push(newMessage);
    messages[0] = messages[0] + rest.join(NESTED[1]);
  }
  const conventionalCommits = messages[0].split(TYPE_SPLIT).filter(Boolean);
  return [...conventionalCommits, ...messages.slice(1)];
}

function lineOf(text, offset) {
  return text.slice(0, offset).split("\n").length;
}

function failure(message, scope, part, start, index, count, error) {
  const at = /at (\d+):(\d+)/.exec(error.message);
  const where = count > 1 ? `part ${index + 1} of ${count}` : "the message";
  const first = part.split(/\r?\n/)[0];
  const lines = [`pr-message: ${where}, "${first}", cannot be parsed: ${error.message.replace(/\r/g, "\\r").replace(/\n/g, "\\n")}`];
  if (!at) return lines;
  const [partLine, column] = [Number(at[1]), Number(at[2])];
  const line = start === -1 ? partLine : lineOf(message, start) + partLine - 1;
  const text = (start === -1 ? part : message).split("\n")[line - 1].replace(/\r$/, "");
  const of = start === -1 ? "of that part, which is not contiguous in the message" : `of ${scope}`;
  lines.push(`  line ${line}, column ${column} ${of}: ${text}`);
  lines.push(`  release-please drops this part; ${partLine === 1 ? HEADER_HINT : FOOTER_HINT}`);
  return lines;
}

export function checkMessage(message, scope = "the whole message") {
  const parts = splitMessages(message);
  const stdout = [], stderr = [];
  let cursor = 0;
  parts.forEach((part, index) => {
    const start = message.indexOf(part, cursor);
    if (start !== -1) cursor = start + part.length;
    try {
      parser(part);
    } catch (error) {
      stderr.push(...failure(message, scope, part, start, index, parts.length, error));
    }
  });
  const failed = stderr.filter(l => l.startsWith("pr-message: ")).length;
  stdout.push(parts.length > 1
    ? `pr-message: ${parts.length} messages, release-please writes one changelog line for each; ${failed} cannot be parsed`
    : `pr-message: 1 message; ${failed ? "it cannot be parsed" : "it parses"}`);
  return { code: failed ? 1 : 0, stdout, stderr };
}

export function checkPullRequest({ title, body, number, headRef }) {
  if (headRef === RELEASE_REF) {
    return { code: 0, stdout: [`pr-message: ${headRef} is release-please's release pull request, which is not checked`], stderr: [] };
  }
  const expected = `${title} (#${number})`;
  const text = overrideText(body);
  if (!text) {
    return { code: 1, stdout: [], stderr: [
      "pr-message: the body holds no commit override block. GitHub re-wraps the body when it writes the squash " +
        "commit, so release-please must read the block instead, and the block's line is the changelog line.",
      "  add these three lines to the body:",
      `  ${OVERRIDE[0]}`, `  ${expected}`, `  ${OVERRIDE[1]}`] };
  }
  const found = text.split("\n")[0].replace(/\r$/, "");
  if (found !== expected) {
    return { code: 1, stdout: [], stderr: [
      "pr-message: the first line of the override text is not the title and number of this pull request",
      `  found:    ${found}`, `  expected: ${expected}`] };
  }
  return checkMessage(text, "the override text");
}

const BAD = "print(f(x)) is called.";
const block = text => `Some prose.\n\n${OVERRIDE[0]}\n${text}\n${OVERRIDE[1]}`;
const crlf = text => text.replace(/\n/g, "\r\n");
const ADD = [OVERRIDE[0], "fix: a title (#7)", OVERRIDE[1]];
const ROWS = [
  [1, { body: "It changes the parser." }, 1, ADD],
  [2, { body: "" }, 1, ADD],
  [3, { body: block("") }, 1, ADD],
  [4, { body: `${BAD}\n\n${OVERRIDE[0]}\nfix: a title (#7)\n${OVERRIDE[1]}` }, 0, ["1 message"]],
  [5, { body: block("fix: a title") }, 1, ["found:    fix: a title\n", "expected: fix: a title (#7)"]],
  [6, { body: block("fix: another title (#7)") }, 1, ["found:    fix: another title (#7)", "expected: fix: a title (#7)"]],
  [7, { title: "a title", body: block("a title (#7)") }, 1, ["line 1,"]],
  [8, { body: block(`fix: a title (#7)\n\n${BAD}`) }, 1,
    ["line 3, column 8 of the override text", BAD, "begins with a word directly followed by `(`"]],
  [9, { body: block("fix: a title (#7)\n\nfeat: two (#7)") }, 0, ["2 messages"]],
  [10, { body: block("fix: a title (#7)\n\nfeat: two (#7)\nprint(f(x)) again.") }, 1, ["part 2 of 2, \"feat: two (#7)\""]],
  [11, { body: crlf(`${BAD}\n\n${OVERRIDE[0]}\nfix: a title (#7)\n${OVERRIDE[1]}`) }, 0, ["1 message"]],
  [11, { body: crlf(block("fix: a title (#7)\n\nfeat: two (#7)")) }, 0, ["2 messages"]],
  [12, { headRef: "release-please--branches--main--components--okf-builder", body: "It changes the parser." }, 0,
    ["release pull request, which is not checked"]],
  ["12b", { headRef: "release-please--fix-x", body: "It changes the parser." }, 1, ADD],
];

function selfTest() {
  const wrong = [];
  for (const [row, pr, code, words] of ROWS) {
    const result = checkPullRequest({ title: "fix: a title", number: 7, headRef: "okf-x", ...pr });
    const said = [...result.stdout, ...result.stderr].join("\n") + "\n";
    const stream = code === 0 ? result.stdout.join("\n") : result.stderr.join("\n") + "\n";
    const missing = words.filter(w => !stream.includes(w));
    const strayStderr = code === 0 && result.stderr.length > 0;
    if (result.code !== code || missing.length || strayStderr) {
      wrong.push(`row ${row} (body ${JSON.stringify(pr.body)}): exit ${result.code}, expected ${code}` +
        (missing.length ? `; output lacks ${JSON.stringify(missing)}` : "") +
        (strayStderr ? "; stderr not empty" : "") + `\n    ${said.trimEnd().replace(/\n/g, "\n    ")}`);
    }
  }
  if (wrong.length) {
    console.error(`pr-message self-test: ${wrong.length} of ${ROWS.length} cases disagree with the table\n  ${wrong.join("\n  ")}`);
    return 1;
  }
  console.log(`pr-message self-test: ${ROWS.length} cases of rows 1 to 12b hold`);
  return 0;
}

function main(argv) {
  if (argv.includes("--self-test")) return selfTest();
  let result;
  if (argv.includes("--stdin")) {
    result = checkMessage(readFileSync(0, "utf8").replace(/\n+$/, ""));
  } else {
    const { PR_TITLE: title, PR_BODY: body = "", PR_NUMBER: number, PR_HEAD_REF: headRef } = process.env;
    if (!headRef || (headRef !== RELEASE_REF && (!title || !number))) {
      console.error("pr-message: PR_TITLE, PR_NUMBER and PR_HEAD_REF must be set, or pass --stdin or --self-test");
      return 2;
    }
    result = checkPullRequest({ title, body, number, headRef });
  }
  result.stdout.forEach(l => console.log(l));
  result.stderr.forEach(l => console.error(l));
  return result.code;
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2));
}
