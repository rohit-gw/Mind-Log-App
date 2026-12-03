"""
MindLog — Self-contained Interactive HTML5/JS Somatic & Calm Widgets
Zero external CDNs, zero network calls — runs 100% locally in Streamlit.
"""
from __future__ import annotations

import json


def render_breathing_pacer_html(protocol: dict) -> str:
    """Animated guided breathing ring supporting Box, 4-7-8, and Physiological Sigh."""
    phases_json = json.dumps(protocol["phases"])
    cycles = int(protocol["cycles"])
    title = protocol["title"]
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        * {{ box-sizing: border-box; }}
        body {{
          margin: 0; padding: 12px; background: #0D1B2A; color: #CCD6E0;
          font-family: 'Segoe UI', sans-serif; text-align: center;
        }}
        .card {{
          background: #142A40; border: 1px solid #1A3A5C; border-radius: 16px;
          padding: 18px; max-width: 460px; margin: 0 auto;
        }}
        .ring-wrap {{
          height: 156px; display: flex; align-items: center; justify-content: center;
        }}
        .ring {{
          width: 96px; height: 96px; border-radius: 50%;
          background: rgba(0, 201, 177, 0.14); border: 4px solid #00C9B1;
          display: flex; align-items: center; justify-content: center;
          font-size: 26px; font-weight: 700; color: #FFFFFF;
          transition: transform 0.9s ease-in-out, border-color 0.4s ease;
        }}
        .phase {{ font-size: 16px; font-weight: 700; color: #00C9B1; margin-top: 6px; }}
        .cycle {{ font-size: 12px; color: #CCD6E0; opacity: 0.8; margin-top: 2px; }}
        .controls {{ margin-top: 14px; display: flex; gap: 8px; justify-content: center; }}
        button {{
          border: none; border-radius: 10px; padding: 8px 16px; font-weight: 700;
          cursor: pointer; font-size: 13px;
        }}
        .btn-start {{ background: #00C9B1; color: #0D1B2A; }}
        .btn-reset {{ background: #0D1B2A; color: #CCD6E0; border: 1px solid #1A3A5C; }}
      </style>
    </head>
    <body>
      <div class="card">
        <div class="ring-wrap">
          <div id="ring" class="ring">Ready</div>
        </div>
        <div id="phase" class="phase">{title}</div>
        <div id="cycle" class="cycle">Cycle 0 of {cycles}</div>
        <div class="controls">
          <button id="toggleBtn" class="btn-start" onclick="toggleBreath()">Start</button>
          <button class="btn-reset" onclick="resetBreath()">Reset</button>
        </div>
      </div>
      <script>
        const phases = {phases_json};
        const totalCycles = {cycles};
        let running = false, timer = null, pIdx = 0, secLeft = phases[0].seconds, cycle = 1;

        function renderState() {{
          const ring = document.getElementById("ring");
          const phaseEl = document.getElementById("phase");
          const cycleEl = document.getElementById("cycle");
          if (!running && cycle === 1 && pIdx === 0 && secLeft === phases[0].seconds) {{
            ring.textContent = "Ready";
            ring.style.transform = "scale(1)";
            ring.style.borderColor = "#00C9B1";
            phaseEl.textContent = "{title}";
            phaseEl.style.color = "#00C9B1";
            cycleEl.textContent = "Cycle 0 of " + totalCycles;
            return;
          }}
          const ph = phases[pIdx];
          ring.textContent = secLeft;
          ring.style.transform = "scale(" + ph.scale + ")";
          ring.style.borderColor = ph.color;
          phaseEl.textContent = ph.label;
          phaseEl.style.color = ph.color;
          cycleEl.textContent = "Cycle " + cycle + " of " + totalCycles;
        }}

        function step() {{
          if (!running) return;
          renderState();
          secLeft -= 1;
          if (secLeft <= 0) {{
            pIdx = (pIdx + 1) % phases.length;
            if (pIdx === 0) {{
              if (cycle >= totalCycles) {{
                running = false;
                clearInterval(timer);
                document.getElementById("toggleBtn").textContent = "Start Again";
                document.getElementById("ring").textContent = "✓";
                document.getElementById("ring").style.transform = "scale(1)";
                document.getElementById("phase").textContent = "Session Complete ✨";
                document.getElementById("phase").style.color = "#00C9B1";
                return;
              }}
              cycle += 1;
            }}
            secLeft = phases[pIdx].seconds;
          }}
        }}

        function toggleBreath() {{
          const btn = document.getElementById("toggleBtn");
          if (running) {{
            running = false;
            clearInterval(timer);
            btn.textContent = "Resume";
          }} else {{
            if (document.getElementById("ring").textContent === "✓") resetBreath();
            running = true;
            btn.textContent = "Pause";
            step();
            timer = setInterval(step, 1000);
          }}
        }}

        function resetBreath() {{
          running = false;
          clearInterval(timer);
          pIdx = 0; secLeft = phases[0].seconds; cycle = 1;
          document.getElementById("toggleBtn").textContent = "Start";
          renderState();
        }}
      </script>
    </body>
    </html>
    """


def render_interactive_grounding_html() -> str:
    """Interactive step-by-step 5-4-3-2-1 Sensory Grounding experience."""
    steps_data = [
        {
            "target": 5,
            "sense": "See",
            "emoji": "👀",
            "color": "#00C9B1",
            "prompt": "Notice 5 things around you right now",
            "chips": ["Soft light", "Window / sky", "Screen glow", "Coffee mug", "Desk corner", "A plant / leaf", "Book / notebook"],
        },
        {
            "target": 4,
            "sense": "Touch",
            "emoji": "✋",
            "color": "#9B5DE5",
            "prompt": "Notice 4 physical sensations you can feel",
            "chips": ["Feet on floor", "Cool keyboard", "Chair back", "Warm clothes", "Calm heartbeat", "Air on hands"],
        },
        {
            "target": 3,
            "sense": "Hear",
            "emoji": "👂",
            "color": "#FFD600",
            "prompt": "Listen carefully for 3 subtle sounds",
            "chips": ["Laptop fan", "Distant traffic", "Birds outside", "My breathing", "Room quietness", "Clock / hum"],
        },
        {
            "target": 2,
            "sense": "Smell",
            "emoji": "🌿",
            "color": "#7BC67E",
            "prompt": "Take a slow breath — notice 2 scents",
            "chips": ["Fresh air", "Tea / coffee", "Soap / clean cloth", "Rain / breeze", "Neutral room air"],
        },
        {
            "target": 1,
            "sense": "Anchor",
            "emoji": "💙",
            "color": "#00C9B1",
            "prompt": "Choose 1 grounding reminder for yourself",
            "chips": ["I am safe in this moment", "One step at a time", "This feeling will pass", "I showed up for myself today"],
        },
    ]
    steps_json = json.dumps(steps_data)
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        * {{ box-sizing: border-box; }}
        body {{
          margin: 0; padding: 10px; background: #0D1B2A; color: #CCD6E0;
          font-family: 'Segoe UI', sans-serif;
        }}
        .card {{
          background: #142A40; border: 1px solid #1A3A5C; border-radius: 16px;
          padding: 18px; max-width: 620px; margin: 0 auto;
        }}
        .stepper {{
          display: flex; justify-content: space-between; align-items: center;
          gap: 6px; margin-bottom: 14px;
        }}
        .step-pill {{
          flex: 1; text-align: center; padding: 7px 4px; border-radius: 10px;
          background: #0D1B2A; border: 1px solid #1A3A5C; font-size: 12px;
          font-weight: 700; cursor: pointer; transition: all 0.2s ease; color: #7F97AE;
        }}
        .step-pill.active {{
          border-color: #00C9B1; color: #FFFFFF; background: #0F2E3D;
        }}
        .step-pill.done {{
          border-color: #7BC67E; color: #7BC67E; background: rgba(123,198,126,0.12);
        }}
        .header-row {{
          display: flex; justify-content: space-between; align-items: center;
          margin-bottom: 8px;
        }}
        .prompt-title {{ font-size: 15px; font-weight: 700; color: #FFFFFF; }}
        .counter-badge {{
          font-size: 12px; font-weight: 700; padding: 4px 10px;
          border-radius: 999px; background: #0D1B2A; border: 1px solid #00C9B1; color: #00C9B1;
        }}
        .progress-track {{
          width: 100%; height: 6px; background: #0D1B2A; border-radius: 999px;
          overflow: hidden; margin-bottom: 12px;
        }}
        .progress-fill {{
          height: 100%; width: 0%; background: #00C9B1; transition: width 0.25s ease;
        }}
        .chips {{ display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 12px; }}
        .chip {{
          background: #0D1B2A; border: 1px solid #1A3A5C; color: #CCD6E0;
          padding: 6px 11px; border-radius: 999px; font-size: 12px;
          cursor: pointer; transition: all 0.15s ease;
        }}
        .chip:hover {{ border-color: #00C9B1; color: #FFFFFF; }}
        .chip.selected {{
          background: rgba(0,201,177,0.18); border-color: #00C9B1; color: #00C9B1; font-weight: 600;
        }}
        .custom-row {{ display: flex; gap: 8px; margin-bottom: 12px; }}
        input {{
          flex: 1; background: #0D1B2A; border: 1px solid #1A3A5C; color: #FFFFFF;
          border-radius: 10px; padding: 8px 12px; font-size: 13px; outline: none;
        }}
        input:focus {{ border-color: #00C9B1; }}
        .btn {{
          border: none; border-radius: 10px; padding: 8px 14px; font-weight: 700;
          cursor: pointer; font-size: 12px;
        }}
        .btn-teal {{ background: #00C9B1; color: #0D1B2A; }}
        .btn-dark {{ background: #0D1B2A; color: #CCD6E0; border: 1px solid #1A3A5C; }}
        .picked-list {{
          display: flex; flex-wrap: wrap; gap: 6px; min-height: 28px;
          padding: 8px; background: #0A1520; border-radius: 10px; border: 1px solid #1A3A5C;
        }}
        .picked-tag {{
          background: #142A40; border: 1px solid #00C9B1; color: #FFFFFF;
          padding: 4px 10px; border-radius: 999px; font-size: 12px; cursor: pointer;
        }}
        .complete-banner {{
          text-align: center; padding: 18px 10px;
        }}
      </style>
    </head>
    <body>
      <div class="card">
        <div id="stepper" class="stepper"></div>
        <div id="stage-body">
          <div class="header-row">
            <div id="promptTitle" class="prompt-title"></div>
            <div id="counterBadge" class="counter-badge"></div>
          </div>
          <div class="progress-track"><div id="progressFill" class="progress-fill"></div></div>
          <div id="chipsHost" class="chips"></div>
          <div class="custom-row">
            <input id="customInput" type="text" placeholder="Or type what you notice and press Enter..." />
            <button class="btn btn-teal" onclick="addCustom()">+ Add</button>
            <button class="btn btn-dark" onclick="resetAll()">Reset</button>
          </div>
          <div id="pickedList" class="picked-list"></div>
        </div>
        <div id="completeBanner" class="complete-banner" style="display:none;">
          <div style="font-size:32px;">🌿✨</div>
          <div style="font-size:16px;font-weight:700;color:#00C9B1;margin:6px 0;">All 5 Senses Grounded!</div>
          <div id="summaryText" style="font-size:12px;color:#CCD6E0;margin-bottom:12px;"></div>
          <button class="btn btn-dark" onclick="resetAll()">Practice Again</button>
        </div>
      </div>
      <script>
        const steps = {steps_json};
        let activeIdx = 0;
        const picked = steps.map(() => []);

        document.getElementById("customInput").addEventListener("keydown", (e) => {{
          if (e.key === "Enter") {{ e.preventDefault(); addCustom(); }}
        }});

        function addCustom() {{
          const inp = document.getElementById("customInput");
          const val = inp.value.trim();
          if (!val) return;
          toggleItem(val);
          inp.value = "";
        }}

        function toggleItem(label) {{
          const arr = picked[activeIdx];
          const target = steps[activeIdx].target;
          const idx = arr.indexOf(label);
          if (idx >= 0) {{
            arr.splice(idx, 1);
          }} else if (arr.length < target) {{
            arr.push(label);
          }}
          if (arr.length >= target && activeIdx < steps.length - 1) {{
            setTimeout(() => {{
              activeIdx += 1;
              render();
            }}, 320);
          }}
          render();
        }}

        function resetAll() {{
          for (let i = 0; i < picked.length; i++) picked[i] = [];
          activeIdx = 0;
          render();
        }}

        function render() {{
          const stepper = document.getElementById("stepper");
          stepper.innerHTML = "";
          let allDone = true;
          steps.forEach((st, i) => {{
            const isDone = picked[i].length >= st.target;
            if (!isDone) allDone = false;
            const pill = document.createElement("div");
            pill.className = "step-pill" + (i === activeIdx ? " active" : "") + (isDone ? " done" : "");
            pill.textContent = (isDone ? "✓ " : "") + st.emoji + " " + st.target + " " + st.sense;
            pill.onclick = () => {{ activeIdx = i; render(); }};
            stepper.appendChild(pill);
          }});

          const stageBody = document.getElementById("stage-body");
          const completeBanner = document.getElementById("completeBanner");
          if (allDone) {{
            stageBody.style.display = "none";
            completeBanner.style.display = "block";
            document.getElementById("summaryText").textContent =
              "You noticed " + picked.reduce((a, b) => a + b.length, 0) +
              " sensory anchors. Tap 'Complete Grounding Check-in' below to log your session.";
            return;
          }}
          stageBody.style.display = "block";
          completeBanner.style.display = "none";

          const cur = steps[activeIdx];
          const curArr = picked[activeIdx];
          document.getElementById("promptTitle").textContent = cur.emoji + " " + cur.prompt;
          const badge = document.getElementById("counterBadge");
          badge.textContent = curArr.length + " / " + cur.target;
          badge.style.borderColor = cur.color;
          badge.style.color = cur.color;

          const fill = document.getElementById("progressFill");
          fill.style.width = Math.round((curArr.length / cur.target) * 100) + "%";
          fill.style.backgroundColor = cur.color;

          const chipsHost = document.getElementById("chipsHost");
          chipsHost.innerHTML = "";
          cur.chips.forEach((c) => {{
            const chip = document.createElement("div");
            chip.className = "chip" + (curArr.includes(c) ? " selected" : "");
            chip.textContent = c;
            chip.onclick = () => toggleItem(c);
            chipsHost.appendChild(chip);
          }});

          const pickedList = document.getElementById("pickedList");
          pickedList.innerHTML = "";
          if (curArr.length === 0) {{
            pickedList.innerHTML = '<span style="font-size:12px;color:#7F97AE;">Tap chips above or type your own to ground this sense...</span>';
          }} else {{
            curArr.forEach((item) => {{
              const tag = document.createElement("span");
              tag.className = "picked-tag";
              tag.textContent = item + "  ✕";
              tag.onclick = () => toggleItem(item);
              pickedList.appendChild(tag);
            }});
          }}
        }}

        render();
      </script>
    </body>
    </html>
    """


def render_worry_dissolver_and_soundscape_html() -> str:
    """Interactive Canvas Worry Particle Dissolver + Offline Web Audio Calm Soundscape Mixer."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        * { box-sizing: border-box; }
        body {
          margin: 0; padding: 10px; background: #0D1B2A; color: #CCD6E0;
          font-family: 'Segoe UI', sans-serif;
        }
        .grid {
          display: grid; grid-template-columns: 1fr 1fr; gap: 14px;
          max-width: 820px; margin: 0 auto;
        }
        @media (max-width: 680px) { .grid { grid-template-columns: 1fr; } }
        .card {
          background: #142A40; border: 1px solid #1A3A5C; border-radius: 16px;
          padding: 16px;
        }
        h4 { margin: 0 0 4px 0; color: #FFFFFF; font-size: 14px; }
        .sub { font-size: 11px; color: #8BA4BE; margin-bottom: 10px; }
        textarea {
          width: 100%; height: 64px; background: #0D1B2A; border: 1px solid #1A3A5C;
          border-radius: 10px; color: #FFFFFF; padding: 8px 10px; font-size: 12px;
          resize: none; outline: none; font-family: inherit;
        }
        textarea:focus { border-color: #9B5DE5; }
        canvas {
          width: 100%; height: 126px; background: #0A1520; border-radius: 10px;
          border: 1px solid #1A3A5C; margin-top: 8px; display: block;
        }
        .btn {
          margin-top: 8px; width: 100%; border: none; border-radius: 10px;
          padding: 9px 12px; font-weight: 700; font-size: 12px; cursor: pointer;
        }
        .btn-purple { background: linear-gradient(90deg, #9B5DE5, #00C9B1); color: #0D1B2A; }
        .sound-row {
          background: #0D1B2A; border: 1px solid #1A3A5C; border-radius: 10px;
          padding: 8px 10px; margin-bottom: 8px;
        }
        .sound-top {
          display: flex; justify-content: space-between; align-items: center;
          font-size: 12px; font-weight: 600; color: #FFFFFF; margin-bottom: 4px;
        }
        input[type="range"] { width: 100%; accent-color: #00C9B1; cursor: pointer; }
        .status-line {
          font-size: 11px; color: #00C9B1; min-height: 16px; margin-top: 6px; text-align: center;
        }
      </style>
    </head>
    <body>
      <div class="grid">
        <!-- Worry Particle Dissolver -->
        <div class="card">
          <h4>✨ Worry Dissolver</h4>
          <div class="sub">Type a heavy worry and release it into calming stardust.</div>
          <textarea id="worryInput" placeholder="What's weighing on you right now?"></textarea>
          <button class="btn btn-purple" onclick="dissolveWorry()">🌬️ Dissolve &amp; Let Go</button>
          <canvas id="particleCanvas" width="360" height="126"></canvas>
          <div id="worryMsg" class="status-line"></div>
        </div>

        <!-- Offline Web Audio Soundscape Mixer -->
        <div class="card">
          <h4>🎧 Calm Soundscape Mixer</h4>
          <div class="sub">100% offline synthesized ambient audio (Web Audio API).</div>

          <div class="sound-row">
            <div class="sound-top"><span>🌧️ Soft Rain</span><span id="rainVal">0%</span></div>
            <input id="rainSlider" type="range" min="0" max="100" value="0" oninput="setRain(this.value)" />
          </div>

          <div class="sound-row">
            <div class="sound-top"><span>🌊 Ocean Waves</span><span id="waveVal">0%</span></div>
            <input id="waveSlider" type="range" min="0" max="100" value="0" oninput="setWave(this.value)" />
          </div>

          <div class="sound-row">
            <div class="sound-top"><span>🔔 432Hz Singing Bowl</span><span id="bowlVal">0%</span></div>
            <input id="bowlSlider" type="range" min="0" max="100" value="0" oninput="setBowl(this.value)" />
          </div>

          <button class="btn" style="background:#0D1B2A;color:#CCD6E0;border:1px solid #1A3A5C;" onclick="muteAll()">🔇 Mute All Sounds</button>
        </div>
      </div>

      <script>
        // ── 1. Particle Worry Dissolver ──
        const canvas = document.getElementById("particleCanvas");
        const ctx = canvas.getContext("2d");
        let particles = [];
        let animId = null;

        const affirmations = [
          "You don't have to solve everything tonight.",
          "Exhale slowly — you released that weight for now.",
          "One quiet breath at a time is more than enough.",
          "Your mind deserves a moment of stillness."
        ];

        function dissolveWorry() {
          const box = document.getElementById("worryInput");
          const text = box.value.trim();
          if (!text) {
            document.getElementById("worryMsg").textContent = "Write a worry above first.";
            return;
          }
          box.value = "";
          const colors = ["#00C9B1", "#9B5DE5", "#FFD600", "#CCD6E0"];
          particles = [];
          for (let i = 0; i < 95; i++) {
            particles.push({
              x: 40 + Math.random() * (canvas.width - 80),
              y: canvas.height * 0.55 + (Math.random() - 0.5) * 36,
              vx: (Math.random() - 0.5) * 1.4,
              vy: -0.6 - Math.random() * 1.8,
              r: 1.5 + Math.random() * 2.8,
              alpha: 1.0,
              color: colors[i % colors.length]
            });
          }
          document.getElementById("worryMsg").textContent =
            affirmations[Math.floor(Math.random() * affirmations.length)];
          if (!animId) animateParticles();
        }

        function animateParticles() {
          ctx.clearRect(0, 0, canvas.width, canvas.height);
          particles = particles.filter(p => p.alpha > 0.02);
          for (const p of particles) {
            p.x += p.vx;
            p.y += p.vy;
            p.alpha *= 0.982;
            ctx.globalAlpha = p.alpha;
            ctx.fillStyle = p.color;
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
            ctx.fill();
          }
          ctx.globalAlpha = 1.0;
          if (particles.length > 0) {
            animId = requestAnimationFrame(animateParticles);
          } else {
            animId = null;
          }
        }

        // ── 2. Offline Web Audio API Ambient Synthesizer ──
        let audioCtx = null;
        let rainGain = null, waveGain = null, bowlGain = null;

        function ensureAudio() {
          if (audioCtx) {
            if (audioCtx.state === "suspended") audioCtx.resume();
            return;
          }
          const AudioContext = window.AudioContext || window.webkitAudioContext;
          audioCtx = new AudioContext();

          // Reusable 3-second pink noise buffer
          const bufSize = audioCtx.sampleRate * 3;
          const noiseBuf = audioCtx.createBuffer(1, bufSize, audioCtx.sampleRate);
          const out = noiseBuf.getChannelData(0);
          let b0=0, b1=0, b2=0, b3=0, b4=0, b5=0, b6=0;
          for (let i = 0; i < bufSize; i++) {
            const white = Math.random() * 2 - 1;
            b0 = 0.99886*b0 + white*0.0555179;
            b1 = 0.99332*b1 + white*0.0750759;
            b2 = 0.96900*b2 + white*0.1538520;
            b3 = 0.86650*b3 + white*0.3104856;
            b4 = 0.55000*b4 + white*0.5329522;
            b5 = -0.7616*b5 - white*0.0168980;
            out[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + white * 0.5362) * 0.04;
            b6 = white * 0.115926;
          }

          // Rain layer (bandpass filtered noise)
          const rainSrc = audioCtx.createBufferSource();
          rainSrc.buffer = noiseBuf; rainSrc.loop = true;
          const rainFilter = audioCtx.createBiquadFilter();
          rainFilter.type = "bandpass"; rainFilter.frequency.value = 1100; rainFilter.Q.value = 0.5;
          rainGain = audioCtx.createGain(); rainGain.gain.value = 0;
          rainSrc.connect(rainFilter); rainFilter.connect(rainGain); rainGain.connect(audioCtx.destination);
          rainSrc.start();

          // Ocean Waves layer (lowpass + slow LFO swell)
          const waveSrc = audioCtx.createBufferSource();
          waveSrc.buffer = noiseBuf; waveSrc.loop = true;
          const waveFilter = audioCtx.createBiquadFilter();
          waveFilter.type = "lowpass"; waveFilter.frequency.value = 420;
          waveGain = audioCtx.createGain(); waveGain.gain.value = 0;
          const waveLfo = audioCtx.createOscillator();
          waveLfo.frequency.value = 0.12;
          const waveLfoGain = audioCtx.createGain();
          waveLfoGain.gain.value = 180;
          waveLfo.connect(waveLfoGain); waveLfoGain.connect(waveFilter.frequency);
          waveSrc.connect(waveFilter); waveFilter.connect(waveGain); waveGain.connect(audioCtx.destination);
          waveSrc.start(); waveLfo.start();

          // 432Hz Singing Bowl layer (warm dual harmonic sine)
          const osc1 = audioCtx.createOscillator(); osc1.frequency.value = 216;
          const osc2 = audioCtx.createOscillator(); osc2.frequency.value = 432;
          bowlGain = audioCtx.createGain(); bowlGain.gain.value = 0;
          const bowlSub = audioCtx.createGain(); bowlSub.gain.value = 0.25;
          osc1.connect(bowlGain); osc2.connect(bowlSub); bowlSub.connect(bowlGain);
          bowlGain.connect(audioCtx.destination);
          osc1.start(); osc2.start();
        }

        function setRain(v) {
          document.getElementById("rainVal").textContent = v + "%";
          ensureAudio();
          rainGain.gain.setTargetAtTime((v / 100) * 0.6, audioCtx.currentTime, 0.1);
        }
        function setWave(v) {
          document.getElementById("waveVal").textContent = v + "%";
          ensureAudio();
          waveGain.gain.setTargetAtTime((v / 100) * 0.75, audioCtx.currentTime, 0.1);
        }
        function setBowl(v) {
          document.getElementById("bowlVal").textContent = v + "%";
          ensureAudio();
          bowlGain.gain.setTargetAtTime((v / 100) * 0.08, audioCtx.currentTime, 0.15);
        }
        function muteAll() {
          document.getElementById("rainSlider").value = 0;
          document.getElementById("waveSlider").value = 0;
          document.getElementById("bowlSlider").value = 0;
          document.getElementById("rainVal").textContent = "0%";
          document.getElementById("waveVal").textContent = "0%";
          document.getElementById("bowlVal").textContent = "0%";
          if (audioCtx) {
            rainGain.gain.setTargetAtTime(0, audioCtx.currentTime, 0.08);
            waveGain.gain.setTargetAtTime(0, audioCtx.currentTime, 0.08);
            bowlGain.gain.setTargetAtTime(0, audioCtx.currentTime, 0.08);
          }
        }
      </script>
    </body>
    </html>
    """


def render_relaxing_game_html() -> str:
    """Zero-stress relaxing Zen Bubble Pop & Ripple Pond mini-game (100% offline)."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        * { box-sizing: border-box; }
        body {
          margin: 0; padding: 10px; background: #0D1B2A; color: #CCD6E0;
          font-family: 'Segoe UI', sans-serif;
        }
        .card {
          background: #142A40; border: 1px solid #1A3A5C; border-radius: 16px;
          padding: 14px; max-width: 760px; margin: 0 auto;
        }
        .topbar {
          display: flex; flex-wrap: wrap; justify-content: space-between;
          align-items: center; gap: 8px; margin-bottom: 10px;
        }
        .mode-group { display: flex; gap: 6px; }
        .btn {
          border: 1px solid #1A3A5C; border-radius: 10px; padding: 6px 12px;
          font-size: 12px; font-weight: 700; cursor: pointer;
          background: #0D1B2A; color: #CCD6E0; transition: all 0.15s ease;
        }
        .btn.active {
          background: #00C9B1; color: #0D1B2A; border-color: #00C9B1;
        }
        .stats {
          font-size: 12px; color: #00C9B1; font-weight: 700;
          background: #0D1B2A; border: 1px solid #1A3A5C;
          padding: 5px 12px; border-radius: 999px;
        }
        canvas {
          width: 100%; height: 255px; display: block; border-radius: 12px;
          background: radial-gradient(circle at 50% 35%, #11273D, #08121E);
          border: 1px solid #1A3A5C; cursor: crosshair;
        }
        .hint {
          margin-top: 8px; font-size: 11px; color: #8BA4BE; text-align: center;
        }
      </style>
    </head>
    <body>
      <div class="card">
        <div class="topbar">
          <div class="mode-group">
            <button id="btnBubble" class="btn active" onclick="setMode('bubble')">🫧 Calm Bubble Pop</button>
            <button id="btnRipple" class="btn" onclick="setMode('ripple')">🌊 Zen Ripple Pond</button>
            <button id="btnSound" class="btn active" onclick="toggleSound()">🔔 Chimes: ON</button>
          </div>
          <div id="statPill" class="stats">Calm Pops: 0</div>
        </div>
        <canvas id="zenCanvas" width="700" height="255"></canvas>
        <div id="hintText" class="hint">
          No timer, no score pressure — gently tap floating bubbles to pop them with soothing chimes.
        </div>
      </div>

      <script>
        const canvas = document.getElementById("zenCanvas");
        const ctx = canvas.getContext("2d");
        let mode = "bubble";
        let soundOn = true;
        let pops = 0;
        let audioCtx = null;

        const palette = ["#00C9B1", "#9B5DE5", "#FFD600", "#7BC67E", "#6EC6FF"];
        const notes = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]; // C5 major pentatonic
        let bubbles = [];
        let ripples = [];
        let fireflies = [];

        function playChime() {
          if (!soundOn) return;
          try {
            if (!audioCtx) {
              const AC = window.AudioContext || window.webkitAudioContext;
              audioCtx = new AC();
            }
            if (audioCtx.state === "suspended") audioCtx.resume();
            const now = audioCtx.currentTime;
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            osc.type = "sine";
            osc.frequency.value = notes[Math.floor(Math.random() * notes.length)];
            gain.gain.setValueAtTime(0.001, now);
            gain.gain.exponentialRampToValueAtTime(0.09, now + 0.02);
            gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.75);
            osc.connect(gain);
            gain.connect(audioCtx.destination);
            osc.start(now);
            osc.stop(now + 0.8);
          } catch (e) {}
        }

        function spawnBubble(randomY) {
          const r = 16 + Math.random() * 20;
          bubbles.push({
            x: r + Math.random() * (canvas.width - 2 * r),
            y: randomY ? Math.random() * canvas.height : canvas.height + r + Math.random() * 40,
            r: r,
            vy: 0.35 + Math.random() * 0.55,
            sway: Math.random() * Math.PI * 2,
            color: palette[Math.floor(Math.random() * palette.length)]
          });
        }

        function spawnFireflies() {
          fireflies = [];
          for (let i = 0; i < 24; i++) {
            fireflies.push({
              x: Math.random() * canvas.width,
              y: Math.random() * canvas.height,
              vx: (Math.random() - 0.5) * 0.45,
              vy: (Math.random() - 0.5) * 0.45,
              r: 1.5 + Math.random() * 2.2,
              phase: Math.random() * Math.PI * 2,
              color: i % 2 === 0 ? "#00C9B1" : "#9B5DE5"
            });
          }
        }

        for (let i = 0; i < 14; i++) spawnBubble(true);
        spawnFireflies();

        function setMode(next) {
          mode = next;
          document.getElementById("btnBubble").className = "btn" + (mode === "bubble" ? " active" : "");
          document.getElementById("btnRipple").className = "btn" + (mode === "ripple" ? " active" : "");
          document.getElementById("hintText").textContent = mode === "bubble"
            ? "No timer, no score pressure — gently tap floating bubbles to pop them with soothing chimes."
            : "Tap or drag across the pond to send calm concentric ripples and watch fireflies drift.";
          document.getElementById("statPill").textContent = mode === "bubble"
            ? "Calm Pops: " + pops
            : "Ripples: " + ripples.length;
        }

        function toggleSound() {
          soundOn = !soundOn;
          const btn = document.getElementById("btnSound");
          btn.textContent = soundOn ? "🔔 Chimes: ON" : "🔇 Chimes: OFF";
          btn.className = "btn" + (soundOn ? " active" : "");
        }

        function getCanvasCoords(evt) {
          const rect = canvas.getBoundingClientRect();
          const scaleX = canvas.width / rect.width;
          const scaleY = canvas.height / rect.height;
          return {
            x: (evt.clientX - rect.left) * scaleX,
            y: (evt.clientY - rect.top) * scaleY
          };
        }

        function addRipple(x, y, color) {
          ripples.push({ x, y, r: 6, maxR: 58 + Math.random() * 25, alpha: 0.85, color });
        }

        canvas.addEventListener("pointerdown", (e) => {
          const pt = getCanvasCoords(e);
          if (mode === "bubble") {
            for (let i = bubbles.length - 1; i >= 0; i--) {
              const b = bubbles[i];
              const dx = pt.x - b.x, dy = pt.y - b.y;
              if (dx * dx + dy * dy <= (b.r + 6) * (b.r + 6)) {
                addRipple(b.x, b.y, b.color);
                bubbles.splice(i, 1);
                spawnBubble(false);
                pops += 1;
                document.getElementById("statPill").textContent = "Calm Pops: " + pops;
                playChime();
                return;
              }
            }
            addRipple(pt.x, pt.y, "#00C9B1");
          } else {
            addRipple(pt.x, pt.y, palette[Math.floor(Math.random() * palette.length)]);
            playChime();
          }
        });

        let lastMoveRipple = 0;
        canvas.addEventListener("pointermove", (e) => {
          if (mode !== "ripple") return;
          const now = Date.now();
          if (now - lastMoveRipple > 110) {
            lastMoveRipple = now;
            const pt = getCanvasCoords(e);
            addRipple(pt.x, pt.y, "#00C9B1");
          }
        });

        function tick() {
          ctx.clearRect(0, 0, canvas.width, canvas.height);

          // Soft ambient fireflies in both modes
          for (const f of fireflies) {
            f.x += f.vx; f.y += f.vy; f.phase += 0.03;
            if (f.x < 0) f.x = canvas.width;
            if (f.x > canvas.width) f.x = 0;
            if (f.y < 0) f.y = canvas.height;
            if (f.y > canvas.height) f.y = 0;
            ctx.globalAlpha = 0.25 + 0.35 * (0.5 + 0.5 * Math.sin(f.phase));
            ctx.fillStyle = f.color;
            ctx.beginPath();
            ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
            ctx.fill();
          }
          ctx.globalAlpha = 1.0;

          if (mode === "bubble") {
            for (let i = 0; i < bubbles.length; i++) {
              const b = bubbles[i];
              b.y -= b.vy;
              b.sway += 0.02;
              b.x += Math.sin(b.sway) * 0.28;
              if (b.y < -b.r - 10) {
                bubbles[i] = {
                  x: b.r + Math.random() * (canvas.width - 2 * b.r),
                  y: canvas.height + b.r + 10,
                  r: b.r,
                  vy: b.vy,
                  sway: Math.random() * Math.PI * 2,
                  color: b.color
                };
              }
              ctx.save();
              ctx.globalAlpha = 0.22;
              ctx.fillStyle = b.color;
              ctx.beginPath();
              ctx.arc(b.x, b.y, b.r, 0, Math.PI * 2);
              ctx.fill();
              ctx.globalAlpha = 0.85;
              ctx.strokeStyle = b.color;
              ctx.lineWidth = 2;
              ctx.stroke();
              // Soft highlight crescent
              ctx.globalAlpha = 0.45;
              ctx.fillStyle = "#FFFFFF";
              ctx.beginPath();
              ctx.arc(b.x - b.r * 0.32, b.y - b.r * 0.32, b.r * 0.22, 0, Math.PI * 2);
              ctx.fill();
              ctx.restore();
            }
          }

          // Expanding ripples
          ripples = ripples.filter(r => r.alpha > 0.03);
          for (const r of ripples) {
            r.r += 1.35;
            r.alpha *= 0.96;
            ctx.save();
            ctx.globalAlpha = r.alpha;
            ctx.strokeStyle = r.color;
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.arc(r.x, r.y, r.r, 0, Math.PI * 2);
            ctx.stroke();
            ctx.restore();
          }

          requestAnimationFrame(tick);
        }

        requestAnimationFrame(tick);
      </script>
    </body>
    </html>
    """

