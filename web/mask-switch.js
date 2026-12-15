function createMaskSwitch({appendMessage, appendActions, makeupMeanings, readColorChoice, ask, messages}) {
  const line = 'I will protect the throne.';
  let scene;
  let actions;

  function removeActions() {
    actions?.remove();
    actions = undefined;
  }

  function close() {
    scene = undefined;
    removeActions();
  }

  function scrollToScene() {
    messages.scrollTop = messages.scrollHeight;
  }

  function chooseInChat(color) {
    return [color, () => ask(color)];
  }

  function renderStage(article, colors) {
    const stage = document.createElement('figure');
    stage.className = 'mask-stage';
    const caption = document.createElement('figcaption');
    caption.textContent = `Adviser: “${line}”`;
    stage.append(caption);
    const views = document.createElement('div');
    views.className = 'mask-stage-views';
    colors.forEach((color, index) => {
      const view = document.createElement('div');
      const mask = document.createElement('div');
      mask.className = 'stage-mask';
      mask.dataset.color = color.toLowerCase();
      mask.setAttribute('aria-hidden', 'true');
      const label = document.createElement('span');
      label.textContent = `${index === 0 ? 'First staging' : 'Second staging'} · ${color}`;
      view.append(mask, label);
      views.append(view);
    });
    stage.append(views);
    article.append(stage);
  }

  function open(name) {
    close();
    scene = {first: null, second: null};
    const opening = name ? `${name}, you’re directing this scene.` : 'You’re directing this scene.';
    const article = appendMessage(`${opening} An adviser promises, “${line}” What makeup color would make their promise feel loyal and brave?`, 'ai');
    actions = appendActions(article, Object.keys(makeupMeanings).map(chooseInChat));
    scrollToScene();
  }

  function pickColor(color) {
    removeActions();
    if (!scene.first) {
      scene.first = color;
      const article = appendMessage(
        `${color} makeup suggests ${makeupMeanings[color]}. Now the twist: the adviser is plotting to betray the ruler. The line stays the same. Switch to a different color to hint at the betrayal.`,
        'ai',
      );
      renderStage(article, [color]);
      actions = appendActions(article, Object.keys(makeupMeanings).filter(choice => choice !== color).map(chooseInChat));
    } else {
      scene.second = color;
      const remark = color === 'White'
        ? 'White gives the audience a clue that the promise may be a lie.'
        : 'White would point more directly to the betrayal because it suggests cunning and treachery.';
      const article = appendMessage(
        `The adviser says the same words both times. ${scene.first} suggests ${makeupMeanings[scene.first]}, while ${color.toLowerCase()} suggests ${makeupMeanings[color]}. ${remark} How did your switch change the way the promise came across? Try one sentence.`,
        'ai',
      );
      renderStage(article, [scene.first, color]);
      actions = appendActions(article, [['Skip explanation', () => finish(false)]]);
    }
    scrollToScene();
  }

  function finish(reflected) {
    close();
    const modelExplanation = 'A strong explanation names the clue the first color gives, then explains how the second color changes what the audience expects.';
    const article = appendMessage(
      reflected ? `${modelExplanation} Want to stage a different version?` : 'Scene complete. Want to stage a different version?',
      'ai',
    );
    actions = appendActions(article, [['Stage it again', () => ask('The Mask Switch')]]);
    scrollToScene();
  }

  function handle(command, question) {
    if (!scene) return false;
    if (command === 'stop mask switch') {
      close();
      appendMessage('Scene closed. You can start The Mask Switch again anytime.', 'ai');
      scrollToScene();
      return true;
    }
    if (scene.second) {
      if (question.endsWith('?')) return false;
      finish(command !== 'skip explanation');
      return true;
    }
    const color = readColorChoice(command);
    if (!color) return false;
    if (color === scene.first) {
      appendMessage('Pick a different color so you can compare the two versions.', 'ai');
      scrollToScene();
    } else {
      pickColor(color);
    }
    return true;
  }

  return {open, close, handle};
}
