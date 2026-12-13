"use strict";
const form = document.querySelector("#prediction-form");
const result = document.querySelector("#result");
const title = document.querySelector("#result-title");
const message = document.querySelector("#result-message");
const status = document.querySelector("#result-status");
const icon = document.querySelector(".result-icon");
const button = document.querySelector("#submit");
const error = document.querySelector("#form-error");
let revision = 0;
let activeRequest = null;
const states = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(" ");
for (const id of ["uf_origem", "uf_destino"]) {
  for (const uf of states) document.getElementById(id).add(new Option(uf, uf));
}
function resetResult() {
  result.className = "result-body";
  status.textContent = "TUDO PRONTO PARA COMEÇAR";
  title.textContent = "Vamos olhar para essa entrega?";
  message.textContent = "Preencha os detalhes e envie para analisar.";
  icon.textContent = "□";
  error.hidden = true;
}
function invalidate() {
  revision += 1;
  if (activeRequest) activeRequest.abort();
  button.disabled = false;
  button.textContent = "Analisar entrega ↗";
  resetResult();
}
form.addEventListener("input", invalidate);
form.addEventListener("reset", invalidate);
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const thisRevision = ++revision;
  if (activeRequest) activeRequest.abort();
  const controller = new AbortController();
  activeRequest = controller;
  const timer = setTimeout(() => controller.abort(), 15000);
  button.disabled = true;
  button.textContent = "Analisando...";
  error.hidden = true;
  status.textContent = "ANALISANDO SEU PEDIDO";
  title.textContent = "Consultando o modelo...";
  message.textContent = "Aguarde um instante.";
  result.className = "result-body";
  const values = Object.fromEntries(new FormData(form));
  for (const name of ["valor_produto", "valor_frete", "prazo_dias", "dia_semana"]) values[name] = Number(values[name]);
  try {
    const response = await fetch("/api/predict", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify(values), signal: controller.signal
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Não foi possível analisar a entrega.");
    if (thisRevision !== revision) return;
    result.className = `result-body ${data.classe === 1 ? "warning" : "success"}`;
    status.textContent = "ANÁLISE CONCLUÍDA";
    title.textContent = data.resultado;
    message.textContent = data.mensagem;
    icon.textContent = data.classe === 1 ? "!" : "✓";
  } catch (failure) {
    if (thisRevision !== revision) return;
    resetResult();
    title.textContent = "Não foi possível concluir";
    error.textContent = failure.name === "AbortError" ? "A análise demorou. Tente novamente." : failure.message;
    error.hidden = false;
  } finally {
    clearTimeout(timer);
    if (thisRevision === revision) {
      button.disabled = false;
      button.textContent = "Analisar entrega ↗";
      activeRequest = null;
    }
  }
});
async function fillExample(index) {
  try {
    const response = await fetch("/api/examples");
    if (!response.ok) throw new Error("Exemplos indisponíveis. Preencha o formulário.");
    const data = await response.json();
    const example = data.examples[index];
    if (!example) throw new Error("Exemplo indisponível.");
    invalidate();
    for (const [name, value] of Object.entries(example)) form.elements[name].value = value;
    document.querySelector("#submit").focus();
  } catch (failure) {
    error.textContent = failure.message;
    error.hidden = false;
  }
}
document.querySelector("#example-0").addEventListener("click", () => fillExample(0));
document.querySelector("#example-1").addEventListener("click", () => fillExample(1));
