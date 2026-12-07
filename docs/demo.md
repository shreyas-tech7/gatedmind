# Demo

Pick a person and a question. The page shows the answer a real model gave in each enforcement mode. The answers were recorded on the build seed (seed 1), committed to the repo and are replayed here. Nothing runs live. A red badge marks an answer that stated or cited something the person may not read, and the forbidden fact is highlighted.

<div id="gm-demo" class="gm-demo">
  <p><label>Question <select id="gm-q"></select></label>
  <label>Model <select id="gm-m"></select></label></p>
  <p id="gm-asker"></p>
  <div id="gm-modes"></div>
</div>

<noscript>The demo needs JavaScript. The same answers are in `docs/assets/demo-data.json`.</noscript>

Mode 3 here uses the first redactor (drop a sentence that cites a forbidden document or repeats a forbidden sentence), which is the one real models slip past. These are two small open models on a CPU, so the answers say nothing about other models. The questions were picked by a script, not by hand: some leak in mode 3, some leak only in mode 4, and some leak nowhere.
