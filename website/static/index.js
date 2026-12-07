const resultPopup = document.getElementById("resultPopup");
const resultImage = document.getElementById("resultImage");
const againBtn = document.getElementById("againBtn");

let audioCtx = null;
let gainNode = null;
let activeAudio = null;
let baseAudio = null;
let fadeTimer = null;
let hideTimer = null;

function clearPopupTimers() {
  if (fadeTimer) {
    clearTimeout(fadeTimer);
    fadeTimer = null;
  }
  if (hideTimer) {
    clearTimeout(hideTimer);
    hideTimer = null;
  }
}

function stopActiveAudio() {
  if (activeAudio) {
    activeAudio.pause();
    activeAudio.currentTime = 0;
    activeAudio.src = "";
    activeAudio = null;
  }
  if (baseAudio) {
    baseAudio.pause();
    baseAudio.currentTime = 0;
    baseAudio.src = "";
    baseAudio = null;
  }
}

async function playBaseSound(src, volume = 0.85) {
  if (!src) return;

  const sound = new Audio(src);
  sound.preload = "auto";
  sound.volume = volume;
  baseAudio = sound;

  sound.addEventListener("error", () => {
    console.error("Base audio error for:", src, sound.error);
  });

  try {
    await sound.play();
  } catch (err) {
    console.warn("Base audio play() rejected:", src, err);
  }
}

async function playBoostedSound(src, gainValue = 1.8) {
  if (!src) return;

  if (activeAudio) {
    activeAudio.pause();
    activeAudio.currentTime = 0;
    activeAudio.src = "";
    activeAudio = null;
  }

  console.log("Playing popup audio:", src);
  const sound = new Audio(src);
  sound.preload = "auto";
  sound.volume = 1.0;
  activeAudio = sound;

  sound.addEventListener("error", () => {
    console.error("Audio element error for:", src, sound.error);
  });

  try {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (AudioContextClass) {
      if (!audioCtx) {
        audioCtx = new AudioContextClass();
        gainNode = audioCtx.createGain();
        gainNode.connect(audioCtx.destination);
      }
      if (audioCtx.state === "suspended") {
        await audioCtx.resume();
      }
      gainNode.gain.value = gainValue;

      const source = audioCtx.createMediaElementSource(sound);
      source.connect(gainNode);
    }

    await sound.play();
  } catch (err) {
    console.warn("WebAudio play failed, trying direct play:", src, err);
    try {
      await sound.play();
    } catch (fallbackErr) {
      console.error("Fallback audio play failed:", src, fallbackErr);
    }
  }
}

function hideRoundResult() {
  clearPopupTimers();
  stopActiveAudio();

  if (resultPopup) {
    resultPopup.classList.remove("popup-fade-out");
    resultPopup.hidden = true;
  }
  if (resultImage) {
    resultImage.hidden = true;
    resultImage.src = "";
  }
}

function startAutoFade(visibleMs = 3500, fadeMs = 500) {
  clearPopupTimers();

  fadeTimer = setTimeout(() => {
    if (resultPopup && !resultPopup.hidden) {
      resultPopup.classList.add("popup-fade-out");
    }
    hideTimer = setTimeout(() => {
      hideRoundResult();
    }, fadeMs);
  }, visibleMs);
}

async function showRoundResult(data) {
  if (!resultPopup || !data) return;

  if (data.status === "won" || data.status === "lost") {
    clearPopupTimers();
    stopActiveAudio();
    resultPopup.classList.remove("popup-fade-out");
    resultPopup.hidden = false;

    const card = resultPopup.querySelector(".result-popup-card");
    if (card) {
      card.classList.remove("popup-pop");
      void card.offsetWidth;
      card.classList.add("popup-pop");
    }

    if (resultImage && data.popup_video) {
      resultImage.src = data.popup_video;
      resultImage.hidden = false;
    }

    const playbackTasks = [];
    if (data.base_audio) {
      playbackTasks.push(playBaseSound(data.base_audio, 0.85));
    }
    if (data.popup_audio) {
      playbackTasks.push(playBoostedSound(data.popup_audio, 1.8));
    }
    await Promise.all(playbackTasks);

    startAutoFade(2500, 500);
  }
}

if (againBtn) {
  againBtn.addEventListener("click", hideRoundResult);
}

window.showRoundResult = showRoundResult;
window.hideRoundResult = hideRoundResult;