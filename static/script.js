async function generate(mode) {
  const text = document.getElementById('text').value;
  const resultDiv = document.getElementById('result');
  resultDiv.innerText = "Generating... Please wait.";

  const res = await fetch('/generate', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ mode, text })
  });

  const data = await res.json();
  resultDiv.innerText = data.output || data.error;
}

function downloadText() {
  const text = document.getElementById('result').innerText;
  const blob = new Blob([text], { type: 'text/plain' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = 'script.txt';
  link.click();
}

async function editAI() {
  const original = document.getElementById('result').innerText;
  const instruction = prompt("Enter your editing instruction:");
  if (!instruction) return;

  const res = await fetch('/edit_ai', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ original, instruction })
  });
  const data = await res.json();
  document.getElementById('result').innerText = data.output || data.error;
}
