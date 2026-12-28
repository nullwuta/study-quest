/**
 * Carrega os scripts do Quest num window falso.
 * O sandbox não expõe localStorage: qualquer acesso falha o teste.
 */
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const ROOT = path.resolve(__dirname, "..");

function loadQuestJs() {
  const sandbox = {
    console,
    Date,
    Math,
    JSON,
    Object,
    Array,
    String,
    Number,
    Boolean,
    Error,
    Map,
    Set,
    parseInt,
    parseFloat,
    isNaN,
    undefined
  };
  sandbox.window = sandbox;
  sandbox.global = sandbox;
  Object.defineProperty(sandbox, "localStorage", {
    configurable: false,
    get() {
      throw new Error("teste não pode tocar localStorage");
    }
  });
  vm.createContext(sandbox);
  for (const file of ["js/projects.js", "js/gates.js", "js/gamification.js", "js/quiz-priority.js"]) {
    const source = fs.readFileSync(path.join(ROOT, file), "utf8");
    vm.runInContext(source, sandbox, { filename: file });
  }
  if (!sandbox.SQGates || !sandbox.SQGamification || !sandbox.SQProjects || !sandbox.SQQuizPriority) {
    throw new Error("scripts do Quest não carregaram");
  }
  return sandbox;
}

module.exports = { loadQuestJs, ROOT };
