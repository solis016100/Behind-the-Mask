const messages = document.querySelector('#messages');
const form = document.querySelector('#ask');
const input = document.querySelector('#question');
const buttons = document.querySelectorAll('button:not(#mic)');
const NAME_KEY = 'behind-the-mask.student-name';
const lessons = [
  ['Face makeup', 'What does red makeup mean?'],
  ['Instruments', 'What is Wuchang?'],
  ['Character roles', 'What are Character Roles?'],
];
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
let tutorActions = null;
const makeupMeanings = {
  Red: 'loyalty and bravery',
  Black: 'impatience and uprightness',
  White: 'cunning and treachery',
  Blue: 'cruelty and violence',
};
const characterScenarios = [
  ['Red', 'A young general stands by a friend even when it puts them in danger.', 'Look for the color that signals both devotion and courage.'],
  ['Black', 'A court official insists on doing what is right, but quickly loses patience.', 'Look for the color that suggests both doing what is right and having a short temper.'],
  ['White', 'An adviser earns the ruler’s trust while secretly plotting to betray them.', 'Look for the color that suggests cleverness used to deceive someone.'],
];
let challenge = null;
let challengeActions = null;
let studentName = readName();

function localGreeting() {
  const hour = new Date().getHours();
  const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
  return studentName ? `${greeting}, ${studentName}!` : `${greeting}!`;
}

function readName() {
  try {
    return localStorage.getItem(NAME_KEY) || '';
  } catch {
    return '';
  }
}

function rememberName(name) {
  studentName = name;
  try {
    if (name) localStorage.setItem(NAME_KEY, name);
    else localStorage.removeItem(NAME_KEY);
  } catch {
    // Storage is optional. The name still works until this page is closed.
  }
}

function appendMessage(text, speaker) {
  const article = document.createElement('article');
  const paragraph = document.createElement('p');
  article.className = `message ${speaker}`;
  if (speaker === 'user') article.setAttribute('aria-label', 'You');
  paragraph.textContent = text;
  article.append(paragraph);
  if (speaker === 'ai') chatVoice.addListen(article, paragraph);
  messages.append(article);
  return article;
}

function appendActions(article, actions) {
  const row = document.createElement('div');
  row.className = 'suggestions';
  for (const [label, run] of actions) {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = label;
    button.addEventListener('click', run);
    row.append(button);
  }
  article.append(row);
  return row;
}

function showQuizActions(article, actions) {
  quizActions?.remove();
  quizActions = appendActions(article, actions);
  quizActions.querySelector('button').focus();
  messages.scrollTop = messages.scrollHeight;
}

function offerLessons(article) {
  tutorActions?.remove();
  tutorActions = appendActions(article, [
    ...lessons.map(([label, question]) => [label, () => teach(question)]),
    ['Design a character', startChallenge],
    ['The Mask Switch', startMaskSwitch],
  ]);
}

function inviteLesson(greeting) {
  const article = appendMessage(`${greeting} Let's start with a short Chinese opera lesson. Pick a topic below.`, 'ai');
  offerLessons(article);
  messages.scrollTop = messages.scrollHeight;
}

function askForName(article) {
  const nameForm = document.createElement('form');
  nameForm.className = 'name-form';
  const nameInput = document.createElement('input');
  nameInput.placeholder = 'Your name';
  nameInput.setAttribute('aria-label', 'Your name');
  nameInput.autocomplete = 'given-name';
  nameInput.maxLength = 50;
  nameInput.required = true;

  const save = document.createElement('button');
  save.type = 'submit';
  save.textContent = 'Continue';
  const skip = document.createElement('button');
  skip.type = 'button';
  skip.textContent = 'Skip';
  nameForm.append(nameInput, save, skip);
  article.append(nameForm);
  tutorActions = nameForm;

  nameForm.addEventListener('submit', event => {
    event.preventDefault();
    const name = nameInput.value.trim();
    if (!name) return;
    rememberName(name);
    inviteLesson(`Nice to meet you, ${name}!`);
  });
  skip.addEventListener('click', () => inviteLesson('Welcome!'));
}

function startTutor() {
  const welcome = document.querySelector('#welcome');
  chatVoice.addListen(welcome.parentElement, welcome);
  if (studentName) {
    welcome.textContent = `${localGreeting()} Ready for a short lesson? Pick a topic below.`;
    offerLessons(welcome.parentElement);
  } else {
    welcome.textContent = `${localGreeting()} I'll be your Chinese opera tutor. What should I call you?`;
    askForName(welcome.parentElement);
  }
}

async function teach(question) {
  const lessonActions = tutorActions;
  lessonActions.querySelectorAll('button').forEach(button => { button.disabled = true; });
  const answered = await ask(question);
  if (tutorActions !== lessonActions) return;
  if (answered) {
    const article = appendMessage('Want to check what you learned? Try the quiz or choose another topic.', 'ai');
    tutorActions.remove();
    tutorActions = appendActions(article, [['Try the quiz', () => {
      tutorActions.remove();
      tutorActions = null;
      startQuiz();
    }], ...lessons.map(([label, prompt]) => [label, () => teach(prompt)])]);
    messages.scrollTop = messages.scrollHeight;
  } else {
    lessonActions.querySelectorAll('button').forEach(button => { button.disabled = false; });
  }
}

function startQuiz() {
  maskSwitch.close();
  endChallenge();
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

function showChallengeActions(article, actions) {
  challengeActions?.remove();
  challengeActions = appendActions(article, actions);
  messages.scrollTop = messages.scrollHeight;
}

function endChallenge() {
  challenge = null;
  challengeActions?.remove();
  challengeActions = null;
}

function startChallenge() {
  maskSwitch.close();
  if (challenge) {
    challengeActions?.querySelector('button').focus();
    return;
  }
  quiz = null;
  quizActions?.remove();
  quizActions = null;
  challenge = {index: 0, reflecting: false};
  showCharacterScenario();
}

function offerCharacterColors(article) {
  showChallengeActions(article, [
    ...Object.keys(makeupMeanings).map(color => [color, () => ask(color)]),
    ['Hint', () => ask('hint')],
    ['Show answer', () => ask('show answer')],
  ]);
}

function showCharacterScenario() {
  const [, prompt] = characterScenarios[challenge.index];
  const article = appendMessage(
    `Round ${challenge.index + 1} of ${characterScenarios.length}. ${prompt} What makeup color would you choose?`,
    'ai',
  );
  offerCharacterColors(article);
}

function checkCharacterColor(guess) {
  const [color] = characterScenarios[challenge.index];
  if (guess && guess !== color) {
    const article = appendMessage(`${guess} suggests ${makeupMeanings[guess]}. Think about the character’s motives and try another color, or ask for a hint.`, 'ai');
    offerCharacterColors(article);
    return;
  }
  challenge.reflecting = true;
  const result = guess ? 'That fits!' : `I’d choose ${color.toLowerCase()}.`;
  const article = appendMessage(
    `${result} ${color} makeup suggests ${makeupMeanings[color]}. How do those traits fit this character? Tell me in one sentence, or skip to the next round.`,
    'ai',
  );
  showChallengeActions(article, [['Skip explanation', () => advanceChallenge(false)]]);
}

function advanceChallenge(reflected) {
  if (reflected) {
    const [color] = characterScenarios[challenge.index];
    appendMessage(`A strong explanation connects the character’s actions to ${makeupMeanings[color]}, the traits their makeup suggests.`, 'ai');
  }
  challenge.index++;
  challenge.reflecting = false;
  if (challenge.index < characterScenarios.length) {
    showCharacterScenario();
    return;
  }
  endChallenge();
  const article = appendMessage('You finished all three character designs. Want to practice again or try the Chinese opera quiz?', 'ai');
  showChallengeActions(article, [['Play again', startChallenge], ['Try the quiz', startQuiz]]);
}

function handleChallenge(command, question) {
  if (!challenge) return false;
  if (challenge.reflecting) {
    if (question.endsWith('?')) return false;
    advanceChallenge(command !== 'skip explanation');
    return true;
  }
  if (command === 'hint') {
    offerCharacterColors(appendMessage(characterScenarios[challenge.index][2], 'ai'));
    return true;
  }
  if (command === 'show answer') {
    checkCharacterColor();
    return true;
  }
  const guess = readColorChoice(command);
  if (!guess) return false;
  checkCharacterColor(guess);
  return true;
}

function readColorChoice(command) {
  const match = /^(?:(?:i (?:choose|pick|would pick)|the answer is) )?(red|black|white|blue)(?: (?:makeup|facial makeup))?$/.exec(command);
  return match ? match[1][0].toUpperCase() + match[1].slice(1) : null;
}

const maskSwitch = createMaskSwitch({appendMessage, appendActions, makeupMeanings, readColorChoice, ask, messages});

function startMaskSwitch() {
  endChallenge();
  quiz = null;
  quizActions?.remove();
  quizActions = null;
  maskSwitch.open(studentName);
}

async function ask(question) {
  appendMessage(question, 'user');
  const command = question.toLowerCase().replace(/[.?!]+$/, '').trim();
  if (['the mask switch', 'mask switch', 'start mask switch'].includes(command)) {
    startMaskSwitch();
    return;
  }
  if (['design a character', 'character challenge', 'start challenge'].includes(command)) {
    startChallenge();
    return;
  }
  if (command === 'stop challenge') {
    endChallenge();
    inviteLesson('You can start another character design whenever you like.');
    return;
  }
  const nameIntroduction = /^(?:my name is|call me)\s+(.{1,50}?)\s*[!.]*$/i.exec(question);
  if (nameIntroduction) {
    rememberName(nameIntroduction[1].trim());
    inviteLesson(`Nice to meet you, ${studentName}!`);
    return;
  }
  if (/^(what(?: is|'s) my name|do you remember my name)[\s?.!]*$/i.test(question)) {
    appendMessage(studentName ? `I remember you as ${studentName}.` : 'You haven’t told me your name yet. You can say “My name is …”.', 'ai');
    messages.scrollTop = messages.scrollHeight;
    return;
  }
  if (/^(forget|clear) my name[\s!.?]*$/i.test(question)) {
    rememberName('');
    inviteLesson('I’ve cleared your saved name.');
    return;
  }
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
    inviteLesson(localGreeting());
    messages.scrollTop = messages.scrollHeight;
    return;
  }
  if (maskSwitch.handle(command, question)) return;
  if (handleChallenge(command, question)) return;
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
    return !reply.abstained;
  } catch {
    appendMessage('I couldn’t load an answer. Please try again.', 'ai');
    return false;
  } finally {
    buttons.forEach(button => { button.disabled = false; });
    messages.scrollTop = messages.scrollHeight;
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  const question = input.value.trim();
  if (question && !form.querySelector('button[type="submit"]').disabled) {
    chatVoice.cancelDictation();
    form.reset();
    ask(question);
  }
});

document.querySelectorAll('.suggestions button').forEach(button => {
  button.addEventListener('click', () => ask(button.textContent));
});

startTutor();
