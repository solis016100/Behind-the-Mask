const messages = document.querySelector('#messages');
const form = document.querySelector('#ask');
const input = document.querySelector('#question');
const buttons = document.querySelectorAll('button');
const quizQuestions = [
  {
    prompt: 'What does red facial makeup symbolize?',
    options: ['Cunning and treachery', 'Loyalty and bravery', 'Cruelty and violence'],
    correct: 1,
    explanation: 'Red facial makeup symbolizes loyalty and bravery.',
  },
  {
    prompt: 'Which kind of instrument does Wuchang use?',
    options: ['Bowed strings', 'Wind instruments', 'Percussion'],
    correct: 2,
    explanation: 'Wuchang is the percussion section of a Peking opera orchestra.',
  },
  {
    prompt: 'Which of these is a wind instrument?',
    options: ['Dizi', 'Pipa', 'Bangu'],
    correct: 0,
    explanation: 'The dizi is a flute. The pipa is grouped under plucked strings, and the bangu under percussion.',
  },
  {
    prompt: 'What kind of character does the Sheng role represent?',
    options: ['Comic characters', 'Painted-face characters', 'Male characters'],
    correct: 2,
    explanation: 'Sheng represents male characters. Chou covers comic roles, and Jing covers painted-face roles.',
  },
  {
    prompt: 'Which opera style is known for face changing?',
    options: ['Peking opera', 'Sichuan opera', 'Cantonese opera'],
    correct: 1,
    explanation: 'Face changing is a signature performance technique associated with Sichuan opera.',
  },
];
let quiz = null;
let quizActions = null;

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

function showQuizActions(article, actions) {
  quizActions?.remove();
  quizActions = document.createElement('div');
  quizActions.className = 'suggestions';
  for (const [label, run] of actions) {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = label;
    button.addEventListener('click', run);
    quizActions.append(button);
  }
  article.append(quizActions);
  quizActions.querySelector('button').focus();
  messages.scrollTop = messages.scrollHeight;
}

function startQuiz() {
  if (quiz) {
    quizActions?.querySelector('button').focus();
    return;
  }
  quiz = {index: 0, correct: 0};
  showQuizQuestion();
}

function showQuizQuestion() {
  const question = quizQuestions[quiz.index];
  const article = appendMessage(`Question ${quiz.index + 1} of ${quizQuestions.length}. ${question.prompt}`, 'ai');
  showQuizActions(article, question.options.map((label, index) => [label, () => checkQuizAnswer(index)]));
}

function checkQuizAnswer(index) {
  const question = quizQuestions[quiz.index];
  appendMessage(question.options[index], 'user');
  const correct = index === question.correct;
  if (correct) quiz.correct++;
  quiz.index++;
  const feedback = `${correct ? 'Correct!' : `The answer is ${question.options[question.correct]}.`} ${question.explanation}`;
  if (quiz.index < quizQuestions.length) {
    const article = appendMessage(feedback, 'ai');
    showQuizActions(article, [['Next question', showQuizQuestion]]);
  } else {
    const article = appendMessage(`${feedback} You got ${quiz.correct} out of ${quizQuestions.length} right.`, 'ai');
    quiz = null;
    showQuizActions(article, [['Play again', startQuiz]]);
  }
}

async function ask(question) {
  appendMessage(question, 'user');
  if (/^(quiz( me)?|start quiz)[\s!.?]*$/i.test(question)) {
    startQuiz();
    return;
  }
  if (/^(stop|end) quiz[\s!.?]*$/i.test(question)) {
    appendMessage(quiz ? 'Quiz stopped. Want to ask me something about Chinese opera?' : 'Type “quiz me” whenever you want to start.', 'ai');
    quiz = null;
    quizActions?.remove();
    quizActions = null;
    messages.scrollTop = messages.scrollHeight;
    return;
  }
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
