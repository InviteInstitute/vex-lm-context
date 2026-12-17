"use strict";
const scenario = document.querySelector("#scenario");
const panels = [...document.querySelectorAll("#compare section")];
const statusLine = document.querySelector("#status");

function render() {
  const sample = document.getElementById("case-" + scenario.value).content;
  const blocks = panels.map((panel) =>
    sample.querySelector(
      '[data-view="' + panel.querySelector("select").value + '"]',
    ),
  );
  const maximum = Math.max(
    ...blocks.map((block) => Number(block.dataset.bytes)),
  );
  const changes = [];
  panels.forEach((panel, i) => {
    const option = panel.querySelector("select").selectedOptions[0];
    const block = blocks[i];
    const bytes = Number(block.dataset.bytes);
    const size = bytes.toLocaleString("en-US") + " bytes";
    const difference =
      bytes < maximum
        ? ((1 - bytes / maximum) * 100).toFixed(1) + "% smaller"
        : "";
    const meter = panel.querySelector("meter");
    meter.max = maximum;
    meter.value = bytes;
    panel.querySelector(".size").textContent = size;
    panel.querySelector(".difference").textContent = difference;
    if (
      panel.dataset.view !== option.value ||
      panel.dataset.case !== scenario.value
    ) {
      panel.dataset.view = option.value;
      panel.dataset.case = scenario.value;
      panel.querySelector("code").textContent = option.dataset.column;
      const output = panel.querySelector("pre");
      output.replaceChildren(...block.cloneNode(true).childNodes);
      output.setAttribute("aria-label", option.text + " output");
      output.scrollTop = 0;
      const button = panel.querySelector("button");
      button.setAttribute("aria-label", "Copy " + option.text);
      button.querySelector("span").textContent = "Copy";
    }
    changes.push([option.text, size, difference].filter(Boolean).join(", "));
  });
  statusLine.textContent = changes.join(". ");
}

for (const panel of panels) {
  const select = panel.querySelector("select");
  select.disabled = false;
  select.addEventListener("change", () => {
    const other = panels.find((p) => p !== panel).querySelector("select");
    // Selecting the opposite format swaps the two views.
    if (other.value === select.value) other.value = panel.dataset.view;
    render();
  });
  const button = panel.querySelector("button");
  const label = button.querySelector("span");
  const output = panel.querySelector("pre");
  let reset;
  button.hidden = false;
  button.addEventListener("click", async () => {
    clearTimeout(reset);
    try {
      await navigator.clipboard.writeText(output.textContent);
      label.textContent = "Copied";
      statusLine.textContent = "Copied " + select.selectedOptions[0].text + ".";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(output);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      label.textContent = "Selected";
      statusLine.textContent = "Use the copy command on your device.";
    }
    reset = setTimeout(() => {
      label.textContent = "Copy";
    }, 2000);
  });
}
scenario.disabled = false;
scenario.addEventListener("change", render);
render();
