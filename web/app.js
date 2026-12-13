const messages = document.querySelector('#messages');
const form = document.querySelector('#ask');
const input = document.querySelector('#question');
const buttons = document.querySelectorAll('button');

function localGreeting() {
  const hour = new Date().getHours();
  const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
  return `${greeting}! What would you like to know about Chinese opera?`;
}

document.querySelector('#welcome').textContent = localGreeting();

function appendMessage(text, speaker) {
  const article = document.createElement('article');
  const paragraph = document.createElement('p');
  article.className = `message ${speaker}`;
  if (speaker === 'user') article.setAttribute('aria-label', 'You');
  paragraph.textContent = text;
  article.append(paragraph);
  messages.append(article);
  return article;
}

async function ask(question) {
  appendMessage(question, 'user');
  if (/^(hi|hello|hey)[\s!.?]*$/i.test(question)) {
    appendMessage(localGreeting(), 'ai');
    messages.scrollTop = messages.scrollHeight;
    return;
  }
  messages.scrollTop = messages.scrollHeight;
  buttons.forEach(button => { button.disabled = true; });
  try {
    const response = await fetch('/api/ask', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question}),
    });
    if (!response.ok) throw new Error('Request failed');
    const reply = await response.json();
    const article = appendMessage(reply.answer, 'ai');
    if (reply.provenance.length) {
      const details = document.createElement('details');
      const summary = document.createElement('summary');
      const trace = document.createElement('pre');
      summary.textContent = 'Sources and reasoning';
      trace.textContent = JSON.stringify({method: reply.method, provenance: reply.provenance}, null, 2);
      details.append(summary, trace);
      article.append(details);
    }
  } catch {
    appendMessage('I couldn’t load an answer. Please try again.', 'ai');
  } finally {
    buttons.forEach(button => { button.disabled = false; });
    messages.scrollTop = messages.scrollHeight;
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  const question = input.value.trim();
  if (question && !form.querySelector('button').disabled) {
    form.reset();
    ask(question);
  }
});

document.querySelectorAll('.suggestions button').forEach(button => {
  button.addEventListener('click', () => ask(button.textContent));
});
