const chatVoice = (() => {
  const mic = document.querySelector('#mic');
  const input = document.querySelector('#question');
  const status = document.querySelector('#voice-status');
  const Recognition = window.SpeechRecognition ?? window.webkitSpeechRecognition;
  const speaker = window.speechSynthesis;
  const language = 'en-US';
  const packOptions = {langs: [language], processLocally: true};
  let recognition;
  let offerPack = false;
  let activeSpeech;

  function resetSpeaker(utterance) {
    if (utterance && activeSpeech?.utterance !== utterance) return;
    if (activeSpeech) {
      activeSpeech.button.textContent = 'Listen';
      activeSpeech = undefined;
    }
  }

  function stopSpeaker() {
    if (!activeSpeech) return;
    resetSpeaker();
    speaker.cancel();
  }

  function addListen(article, paragraph) {
    if (!speaker || !window.SpeechSynthesisUtterance) return;
    const button = document.createElement('button');
    button.className = 'listen';
    button.type = 'button';
    button.textContent = 'Listen';
    button.addEventListener('click', () => {
      const alreadySpeaking = activeSpeech?.button === button;
      stopSpeaker();
      if (alreadySpeaking) return;
      const voices = speaker.getVoices();
      const voice = voices.find(item => item.localService && /^en[-_]/i.test(item.lang))
        ?? voices.find(item => item.localService && /^en$/i.test(item.lang));
      if (!voice) {
        status.textContent = 'An English voice on this device is needed for read-aloud.';
        return;
      }
      cancelDictation();
      status.textContent = '';
      const utterance = new window.SpeechSynthesisUtterance(paragraph.textContent);
      utterance.voice = voice;
      utterance.lang = voice.lang;
      activeSpeech = {button, utterance};
      button.textContent = 'Stop';
      utterance.onend = () => resetSpeaker(utterance);
      utterance.onerror = () => {
        if (activeSpeech?.utterance !== utterance) return;
        resetSpeaker(utterance);
        status.textContent = 'Read-aloud couldn’t start on this device.';
      };
      speaker.speak(utterance);
    });
    article.append(button);
  }

  function resetMic() {
    mic.textContent = 'Mic';
    mic.setAttribute('aria-pressed', 'false');
  }

  function cancelDictation() {
    if (!recognition) return;
    const session = recognition;
    recognition = undefined;
    session.abort();
    resetMic();
    status.textContent = '';
  }

  function startDictation() {
    const session = new Recognition();
    if (!('processLocally' in session)) {
      status.textContent = 'This browser can’t dictate on this device. You can still type your question.';
      return;
    }
    stopSpeaker();
    recognition = session;
    session.processLocally = true;
    session.lang = language;
    session.onresult = event => {
      if (recognition !== session) return;
      const transcript = event.results[0][0].transcript.trim();
      if (transcript) {
        input.value = [input.value.trim(), transcript].filter(Boolean).join(' ').slice(0, input.maxLength);
        input.focus();
        status.textContent = 'Check your transcript, then send it when you’re ready.';
      }
    };
    session.onerror = event => {
      if (recognition !== session) return;
      status.textContent = event.error === 'not-allowed'
        ? 'Allow microphone access in your browser to dictate.'
        : 'Couldn’t hear your question. Try again or type it.';
    };
    session.onend = () => {
      if (recognition !== session) return;
      recognition = undefined;
      resetMic();
      if (status.textContent === 'Listening…') status.textContent = '';
    };
    try {
      session.start();
      mic.textContent = 'Stop';
      mic.setAttribute('aria-pressed', 'true');
      status.textContent = 'Listening…';
    } catch {
      recognition = undefined;
      resetMic();
      status.textContent = 'Microphone access is unavailable. You can still type.';
    }
  }

  if (typeof Recognition?.available === 'function') {
    mic.hidden = false;
    mic.addEventListener('click', async () => {
      if (recognition) {
        recognition.stop();
        return;
      }
      mic.disabled = true;
      try {
        if (offerPack) {
          status.textContent = 'Downloading the English speech pack…';
          const installed = await Recognition.install(packOptions);
          offerPack = false;
          resetMic();
          status.textContent = installed
            ? 'Speech pack ready. Tap Mic to dictate.'
            : 'Couldn’t install the speech pack. You can still type.';
          return;
        }
        const availability = await Recognition.available(packOptions);
        if (availability === 'available') {
          startDictation();
        } else if (availability === 'downloadable' && typeof Recognition.install === 'function') {
          offerPack = true;
          mic.textContent = 'Set up mic';
          status.textContent = 'Tap Set up mic to download the English speech pack.';
        } else {
          status.textContent = 'On-device dictation is unavailable right now. You can still type.';
        }
      } catch {
        offerPack = false;
        resetMic();
        status.textContent = 'Voice input isn’t available in this browser. You can still type.';
      } finally {
        mic.disabled = false;
      }
    });
  }

  return {addListen, cancelDictation};
})();
