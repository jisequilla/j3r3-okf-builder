// check.mjs — Parses a pull request's squash commit message as release-please 17.6.0 reads it, with the parser it pins.
//
// Usage:
//   node check.mjs               the message from PR_TITLE, PR_BODY and PR_NUMBER
//   node check.mjs --stdin       one whole commit message from stdin (no pull request, so no override block)
//   node check.mjs --self-test   the table of ticket okf-6i3, rows 1 to 10, run from inside this file
//
// The message is read in release-please's two steps (src/commit.ts at v17.6.0). preprocessCommitMessage: when the
// pull request's body holds BEGIN_COMMIT_OVERRIDE, the text between it and END_COMMIT_OVERRIDE, trimmed, replaces
// the message if it is not empty; otherwise the message is the squash commit, `<title> (#<number>)`, then a blank
// line and the body when the body is not empty. splitMessages: each nested-commit block is a message of its own,
// and the rest is split at each blank line followed by a Conventional Commits type prefix. Each part is parsed on
// its own, and release-please drops each part that fails: no changelog line, no say in the version.
// Exits 1 naming each part that fails, its first line, and the line and column inside the whole message; prints on
// stdout how many messages there are. Exits 2 on a usage error.
import { parser } from "@conventional-commits/parser";
import { readFileSync } from "node:fs";

const OVERRIDE = ["BEGIN_COMMIT_OVERRIDE", "END_COMMIT_OVERRIDE"];
const NESTED = ["BEGIN_NESTED_COMMIT", "END_NESTED_COMMIT"];
const TYPE_SPLIT = /\r?\n\r?\n(?=(?:feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(?:\(.*?\))?: )/;
const FOOTER_HINT = "a line that begins with a word directly followed by `(` is read as a footer `token(scope)`: " +
  "start the line with other words, or put a space or `- ` first";
const HEADER_HINT = "the first line of a message must be `type(scope): subject` in Conventional Commits";

export function squashMessage({ title, body, number }) {
  const overrideText = (body.split(OVERRIDE[0])[1] || "").split(OVERRIDE[1])[0].trim();
  if (overrideText) return { message: overrideText, override: true };
  const header = `${title} (#${number})`;
  return { message: body.trim() ? `${header}\n\n${body}` : header, override: false };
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

function failure(message, part, start, index, count, error) {
  const at = /at (\d+):(\d+)/.exec(error.message);
  const where = count > 1 ? `part ${index + 1} of ${count}` : "the message";
  const first = part.split(/\r?\n/)[0];
  const lines = [`pr-message: ${where}, "${first}", cannot be parsed: ${error.message.replace(/\r/g, "\\r").replace(/\n/g, "\\n")}`];
  if (!at) return lines;
  const [partLine, column] = [Number(at[1]), Number(at[2])];
  const line = start === -1 ? partLine : lineOf(message, start) + partLine - 1;
  const text = (start === -1 ? part : message).split("\n")[line - 1].replace(/\r$/, "");
  const scope = start === -1 ? "of that part, which is not contiguous in the message" : "of the whole message";
  lines.push(`  line ${line}, column ${column} ${scope}: ${text}`);
  lines.push(`  release-please drops this part; ${partLine === 1 ? HEADER_HINT : FOOTER_HINT}`);
  return lines;
}

export function checkMessage(message) {
  const parts = splitMessages(message);
  const stdout = [], stderr = [];
  let cursor = 0;
  parts.forEach((part, index) => {
    const start = message.indexOf(part, cursor);
    if (start !== -1) cursor = start + part.length;
    try {
      parser(part);
    } catch (error) {
      stderr.push(...failure(message, part, start, index, parts.length, error));
    }
  });
  const failed = stderr.filter(l => l.startsWith("pr-message: ")).length;
  stdout.push(parts.length > 1
    ? `pr-message: ${parts.length} messages, release-please writes one changelog line for each; ${failed} cannot be parsed`
    : `pr-message: 1 message; ${failed ? "it cannot be parsed" : "it parses"}`);
  return { code: failed ? 1 : 0, stdout, stderr };
}

const BAD = "print(f(x)) is called.";
const override = text => `${OVERRIDE[0]}\n${text}\n${OVERRIDE[1]}`;
const ROWS = [
  [1, { title: "fix: a title", body: BAD }, 1, ["line 3, column 8", BAD, "begins with a word directly followed by `(`"]],
  [2, { title: "fix: a title", body: "`print(f(x))` is called." }, 1, ["line 3, column 9"]],
  [3, { title: "fix: a title", body: "print(a,\nb) is called." }, 1, ["line 3, column 9"]],
  [4, { title: "a title", body: "" }, 1, ["line 1,"]],
  [5, { title: "fix: a title", body: "It calls print(f(x)) once." }, 0, []],
  [5, { title: "fix: a title", body: "- print(f(x))" }, 0, []],
  [5, { title: "fix: a title", body: "A sentence (with one pair) and (another)." }, 0, []],
  [5, { title: "fix: a title", body: "" }, 0, []],
  [6, { title: "fix: a title", body: `${BAD}\n\n${override("fix: a title (#1)")}` }, 0, []],
  [7, { title: "fix: a title", body: override("fix: one (#1)\n\nfeat: two (#1)") }, 0, ["2 messages"]],
  [8, { title: "fix: a title", body: "First paragraph.\n\nfix: a second thing\nprint(f(x)) again." }, 1,
    ["part 2 of 2, \"fix: a second thing\"", "line 6, column 8"]],
  [9, { title: "fix: a title", body: "First paragraph.\n\nfix: a second thing" }, 0, ["2 messages"]],
  [10, { title: "fix: a title", body: `A body that parses.\n\n${override("a title")}` }, 1, ["line 1,"]],
];

function selfTest() {
  const wrong = [];
  for (const [row, pr, code, words] of ROWS) {
    const result = checkMessage(squashMessage({ ...pr, number: 1 }).message);
    const said = [...result.stdout, ...result.stderr].join("\n");
    const stream = row === 7 || row === 9 ? result.stdout.join("\n") : said;
    const missing = words.filter(w => !stream.includes(w));
    const strayStderr = code === 0 && result.stderr.length > 0;
    if (result.code !== code || missing.length || strayStderr) {
      wrong.push(`row ${row} (body ${JSON.stringify(pr.body)}): exit ${result.code}, expected ${code}` +
        (missing.length ? `; output lacks ${JSON.stringify(missing)}` : "") +
        (strayStderr ? "; stderr not empty" : "") + `\n    ${said.replace(/\n/g, "\n    ")}`);
    }
  }
  if (wrong.length) {
    console.error(`pr-message self-test: ${wrong.length} of ${ROWS.length} cases disagree with the table\n  ${wrong.join("\n  ")}`);
    return 1;
  }
  console.log(`pr-message self-test: ${ROWS.length} cases of rows 1 to 10 hold`);
  return 0;
}

function main(argv) {
  if (argv.includes("--self-test")) return selfTest();
  let message;
  if (argv.includes("--stdin")) {
    message = readFileSync(0, "utf8").replace(/\n+$/, "");
  } else {
    const { PR_TITLE: title, PR_BODY: body = "", PR_NUMBER: number } = process.env;
    if (!title || !number) {
      console.error("pr-message: PR_TITLE and PR_NUMBER must be set, or pass --stdin or --self-test");
      return 2;
    }
    const built = squashMessage({ title, body, number });
    if (built.override) console.log("pr-message: the body's override block replaces the squash commit message");
    message = built.message;
  }
  const result = checkMessage(message);
  result.stdout.forEach(l => console.log(l));
  result.stderr.forEach(l => console.error(l));
  return result.code;
}

process.exitCode = main(process.argv.slice(2));
