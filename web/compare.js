"use strict";
const byId = (id) => document.getElementById(id);
const scenario = byId("scenario");
const formats = document.querySelectorAll('input[name="view"]');
const output = byId("output");
const copy = byId("copy");
const statusLine = byId("status");
let reset;
function render(announce) {
  const sample = byId("case-" + scenario.value).content;
  const original = Number(sample.querySelector("pre").dataset.bytes);
  for (const radio of formats) {
    const block = sample.querySelector('[data-view="' + radio.value + '"]');
    const size = Number(block.dataset.bytes);
    const meter = radio.parentElement.querySelector("meter");
    meter.max = original;
    meter.value = size;
    radio.parentElement.querySelector(".size").textContent =
      size.toLocaleString("en-US") + " B";
    if (!radio.checked) continue;
    byId("name").textContent = radio.dataset.field;
    byId("info").textContent = radio.dataset.info;
    output.textContent = block.textContent;
    output.scrollTop = 0;
    byId("length").textContent =
      size.toLocaleString("en-US") +
      " bytes" +
      (size === original
        ? " · Original size"
        : " · " +
          (100 - (size / original) * 100).toFixed(1) +
          "% smaller than original JSON");
    byId("command").textContent =
      "python3 -m vex_lm_context demo " +
      scenario.value +
      " --view " +
      radio.value;
    byId("note").textContent = sample.querySelector("p").textContent;
    if (announce)
      statusLine.textContent =
        radio.dataset.field +
        ". " +
        byId("length").textContent +
        ". " +
        byId("note").textContent;
  }
  copy.querySelector("span").textContent = "Copy";
}
document.querySelector("fieldset").disabled = false;
scenario.parentElement.hidden = false;
copy.hidden = false;
scenario.addEventListener("change", () => render(true));
formats.forEach((radio) =>
  radio.addEventListener("change", () => render(true)),
);
copy.addEventListener("click", async () => {
  const label = copy.querySelector("span");
  clearTimeout(reset);
  try {
    await navigator.clipboard.writeText(output.textContent);
    label.textContent = "Copied";
    statusLine.textContent = "Copied the selected example.";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(output);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    label.textContent = "Text selected";
    statusLine.textContent =
      "Use your device’s copy command to copy the selected text.";
  }
  reset = setTimeout(() => {
    label.textContent = "Copy";
  }, 2400);
});
render(false);
