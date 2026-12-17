// Evening on the high street. All coordinates are in the illustration's local space.
(() => {
  'use strict';
  const repeat = (count, paint) => Array.from({length: count}, (_, i) => paint(i)).join('');
  const stamp = (id, x, y, scale = 1) =>
    `<use href="#cb-${id}" transform="translate(${x} ${y}) scale(${scale})"/>`;

  // SVG's own clock keeps the choreography in sync. Geometry is sampled once on
  // mount, including the footfalls and pedal paths. No frame callbacks are needed.
  const turn = Math.PI * 2;
  const round = n => Math.round(n * 100) / 100;
  const points = (...coords) => coords.map(round).join(' ');
  const sample = (action, steps = 24) => Array.from({length: steps + 1}, (_, i) => action(i / steps));

  function motion(property, duration, values, times, offset = 0) {
    const transform = property === 'translate' || property === 'rotate';
    const tag = transform ? 'animateTransform' : 'animate';
    const attrs = transform ? `attributeName="transform" type="${property}"` : `attributeName="${property}"`;
    return `<${tag} ${attrs} dur="${duration}s" begin="-${round(offset)}s" repeatCount="indefinite"
      values="${values.join(';')}" ${times ? `keyTimes="${times.join(';')}"` : ''}/>`;
  }

  // Each ankle follows the ground or a pedal. Solve the knee as the intersection
  // of two circles with the same radius, one centered on the hip and one on the foot.
  function leg(hipX, hipY, x, y, length, direction) {
    const dx = x - hipX;
    const dy = y - hipY;
    const bend = direction * Math.sqrt(Math.max(0, length ** 2 / (dx ** 2 + dy ** 2) - .25));
    const knee = points(hipX + dx / 2 + dy * bend, hipY + dy / 2 - dx * bend);
    return `M${points(hipX,hipY)}L${knee} ${points(x,y)}`;
  }

  function stride(phase, distance) {
    // During the planted half-step the foot moves back at the speed of the street.
    if (phase <= .5) return [distance * (.25 - phase), 0];
    const swing = (phase - .5) * turn;
    return [-distance * .25 * Math.cos(swing), 5 * Math.sin(swing)];
  }

  function walk(direction, duration, distance, height) {
    const bob = t => 1.15 * Math.cos(t * turn * 2);
    const legs = repeat(2, i => {
      const frames = sample(t => {
        const [along, lift] = stride((t + .5 * i) % 1, distance);
        const x = direction * along;
        const y = -2.6 - lift;
        return {
          path: leg(0, -height + bob(t), x, y, (height - 1.25) / 2, direction),
          foot: points(x, y),
          angle: round(direction * 6 * lift)
        };
      });
      const animate = (property, name) => motion(property, duration, frames.map(f => f[name]));
      return `
        <path d="${frames[0].path}" stroke="${i ? '#22423c' : '#312a27'}" stroke-width="5.6">
          ${animate('d', 'path')}
        </path>
        <g>${animate('translate', 'foot')}
          <g transform="scale(${direction} 1)">
            <path d="M-3-1h5l4 1q3 1 2 3H-3Z" fill="#34251f">${animate('rotate', 'angle')}</path>
          </g>
        </g>`;
    });
    return {legs, rise:motion('translate', duration / 2, sample(t => points(0, bob(t / 2)), 12))};
  }

  function across(x, y, speed) {
    const start = speed > 0 ? -71 : 691;
    const end = 620 - start;
    return motion('translate', round((end - start) / speed),
      [points(start,y), points(end,y)], null, (x - start) / speed);
  }

  function dogLegs(period, speed) {
    return repeat(4, i => {
      const x = i % 2 === 0 ? -6 : 5;
      const frames = sample(t => {
        const [along, lift] = stride((t + i * .25) % 1, speed * period);
        return leg(x, -7, x - along, -1.5 - .47 * lift, 3.9, x < 0 ? 1 : -1);
      });
      return `<path d="${frames[0]}" stroke="${i < 2 ? '#60351f' : '#90442a'}" stroke-width="3.2">
        ${motion('d', period, frames)}</path>`;
    });
  }

  function spinPedal(phase, duration) {
    const frames = sample(t => {
      const angle = (t + phase) * turn;
      const x = 16 + 4.7 * Math.cos(angle);
      const y = 4.7 * Math.sin(angle);
      return {path:leg(9, -21, x, y - .6, 13.4, 1), foot:points(x,y), crank:`M16 0L${points(x,y)}`};
    }, 32);
    return `
      <path stroke="#382e25" stroke-width="2" d="${frames[0].crank}">
        ${motion('d', duration, frames.map(f => f.crank))}
      </path>
      <path stroke="${phase === 0 ? '#294543' : '#19302d'}" stroke-width="5.2" d="${frames[0].path}">
        ${motion('d', duration, frames.map(f => f.path))}
      </path>
      <g>${motion('translate', duration, frames.map(f => f.foot))}
        <path d="M-3-2h5l5 2v2H-3Z" fill="#4b2e23"/>
        <path d="M-2 2h8" stroke="#ffdda3" stroke-width="1.3"/>
      </g>`;
  }

  function wheels(speed) {
    const rpmPeriod = round(turn * 11.5 * 1.12 / speed);
    return [0,34].map(x => `<g transform="translate(${x} 0)">
      <circle r="11.5" stroke="#202e2c" stroke-width="2.4"/>
      <circle r="9.9" stroke="#ffdd9b" stroke-width=".75"/>
      <g>
        ${speed ? motion('rotate', rpmPeriod, [0,360]) : ''}
        <path d="M-11 0h22M0-11v22M-8-8 8 8M-8 8 8-8" stroke="#75543c" opacity=".56" stroke-width=".65"/>
        <path d="M0 6v2.8" stroke="#fff0af" stroke-width="2.2"/>
      </g>
    </g>`).join('');
  }


  const inks = `
    <linearGradient id="cb-edge">
      <stop stop-color="white" stop-opacity="0"/>
      <stop offset=".09" stop-color="white"/>
      <stop offset=".91" stop-color="white"/>
      <stop offset="1" stop-color="white" stop-opacity="0"/>
    </linearGradient>
    <mask id="cb-sidewalk"><path d="M12 232h596v119H12Z" fill="url(#cb-edge)"/></mask>
    <linearGradient id="cb-sun" x2="0" y2="1">
      <stop stop-color="#f39152"/><stop offset=".86" stop-color="#ffcf72"/>
    </linearGradient>
    <linearGradient id="cb-glow" x2="0" y2="1">
      <stop stop-color="#9c4326"/><stop offset=".41" stop-color="#ee924b"/><stop offset="1" stop-color="#ffdf8a"/>
    </linearGradient>
    <linearGradient id="cb-glass" x2=".3" y2="1">
      <stop stop-color="#1c4342"/><stop offset=".72" stop-color="#507368"/><stop offset="1" stop-color="#d89c53"/>
    </linearGradient>
    <pattern id="cb-brick" width="21" height="10" patternUnits="userSpaceOnUse">
      <path d="M0 .2h21M0 5h21M4 0v5m10.5 0v5" stroke="#ffd6a3" opacity=".38" stroke-width=".8"/>
    </pattern>
    <pattern id="cb-hatch" width="4" height="4" patternUnits="userSpaceOnUse">
      <path stroke="#362d23" d="M-1 1 1-1m3 1L0 4m3 1 2-2" stroke-width=".8" opacity=".45"/>
    </pattern>
    <pattern id="cb-tower" width="5" height="6" patternUnits="userSpaceOnUse">
      <path d="M1 1h2v3H1z" fill="#ffefd1" opacity=".7"/>
    </pattern>
    <pattern id="cb-gleam" width="40" height="50" patternUnits="userSpaceOnUse">
      <path d="M3 52 30-2M14 52 41-2" stroke="#fff9cd" stroke-width="5" opacity=".17"/>
    </pattern>
    <pattern id="cb-dapple" width="22" height="21" patternUnits="userSpaceOnUse">
      <path d="M0 6q0-5 4-5Q3 5 0 6m7 10q0-5 5-6 0 4-5 6m7 3q-2-7 2-5l-2 5m0-12q-2-5 0-5l2 6" fill="#fff7b4" opacity=".39"/>
    </pattern>`;

  function skyline() {
    return `
      <path fill="#fff0d7" d="M72 139Q81 85 164 88Q254-27 382 39q69-12 104 49 67-7 69 72H72Z"/>
      <path fill="#fce5ca" d="M13 138q0-6 17-7-1-13 12-12 1-12 18-13 5-19 26-17 4-7 11-7 6-24 27-22 12-22 33-12 8 4 9 14 14 0 16 9 12 0 15 12h-72l-17 18h66l-15 15H75l-3 22ZM343 49q0-6 18-6 5-18 20-13 3-10 14-10 21-1 24 21 14-3 22 8ZM496 128q8-32 33-27 10-22 25-11 5 3 7 12 24-5 22 12 17 1 16 14Z"/>
      <circle cx="295" cy="77" r="49" fill="url(#cb-sun)"/>
      <path stroke="#fff8e6" stroke-width="3" d="M218 66h51m-30 5h47m33-21h43m-49 36h52"/>
      <path fill="#fffbf4" d="M57 98h86q-5-6-18-6-9-11-26-5-8-12-32-6ZM241 85h35q-4-6-11-4-8-11-19-4Z"/>
      <g fill="#e0b997">
        <path d="M44 151v-37h15v-8h13v8h12V99h29V83h8v-8h23v26h14V85h22V72h8v-5h30v10h14V53h17v8h6v45h12V90h13v-9h16v24h15V90h7V74h26v15h15V61h18v-7h11v37h32V78h17V67h23v36h16V89h30v21h21V94h21v9h11v36Z"/>
        <path fill="url(#cb-tower)" d="M87 102h22v43H87zm31-18h22v35h-22zm116-19h17v44h-17zm89 14h18v24h-18zm42-14h11v49h-11zm77 6h14v56h-14zm100 26h15v39h-15z"/>
      </g>
      <!-- Chicago's stepped tower and the cross-braces of the Hancock Center. -->
      <g transform="translate(163 3)">
        <path d="M15 27V0m0 11h1v16M32 27V3m0 9h1v15" stroke="#536863" stroke-width="1.4"/>
        <path fill="#5b7772" d="M0 112V67h8V27h31v48h8v37Z"/>
        <path fill="#354f50" d="M26 27h13v48h8v37H26ZM0 67h10v45H0Z"/>
        <path stroke="#d0bf93" d="M12 30v75m4-75v72m4-72v79m4-79v71m6-69v77m5-77v71"/>
        <path stroke="#354f50" stroke-width="3" d="M8 44h31M8 63h31M8 82h31"/>
        <path fill="#93a799" d="M-9 112V83H9v29zm48 0V55h8v57Z"/>
      </g>
      <g transform="translate(115 53)">
        <path d="M9 6V-10M25 5V-9" stroke="#869489" stroke-width="1.6"/>
        <path fill="#92a092" d="M0 68 5 5h24l5 63Z"/>
        <path d="M6 7h21L4 29h25L2 55h30L6 29 27 7M7 8l21 21" stroke="#fff0c6" stroke-width="1.5"/>
      </g>
      <!-- The mirrored crowns of One and Two Liberty Place. -->
      <g transform="translate(448 29)">
        <path d="M-15 30V14M3 17V-5" stroke="#597a76" stroke-width="1.4"/>
        <path d="M-24 77V45l9-20 6 13v-4l12-24 12 24v43Z" fill="#6b9390"/>
        <path d="M-15 25v47h6V38Zm18-15v62h12V34Z" fill="#39615d"/>
        <path d="M-24 46h14V34H15M-10 40h25M-4 35v35m7-59v59m6-35v35" stroke="#d2d6b1" stroke-width="1.25"/>
      </g>
      <!-- The clock and lantern of Philadelphia City Hall. -->
      <g transform="translate(404 5)">
        <path d="M-1 18v-5l-3-1 2-5 1-1-1-3h-2l3-1 1-2 3 1v5l3 7-3-1v6Z" fill="#435b56"/>
        <path d="M-17 97V63l4-2V49l5-8V29l4-12h8l4 12v12l5 8v12l4 2v34Z" fill="#4f7970"/>
        <path fill="#e5b17f" d="M-8 33H8v8H-8Zm-6 16h28v12h-28Zm-4 20h36v32h-36Z"/>
        <path fill="#49635b" d="M-9 51h3v9h-3zm7 0h4v9h-4zm8 0h3v9H6z"/>
        <path stroke="#35554d" stroke-width="1.7" d="M-10 32h20m-20 9h20m-25 8h30m-31 12h32m-37 8h42m-42 22h42"/>
        <path stroke="#ffebc0" stroke-width="2.4" d="M-15 69v21m30-21v21"/>
        <circle cy="79" r="10" fill="#fff0c7" stroke="#35554d" stroke-width="3"/>
        <path d="M0 73v6l5 2" stroke="#35554d" stroke-width="1.7"/>
        ${repeat(12, i => `<path transform="rotate(${i * 30} 0 79)" d="M0 71v1" stroke="#6d4835"/>`)}
      </g>
      <path fill="#a3afa0" d="M39 149v-21h27v-16h30V99h13v29h29v-22h15V88h16v37h39v-25h13V79h23v30h30v-8h17V91h26v13h19V81h16V55l9-16 8 16v26h15v21h41V88h13V76h13v25h34v57Z"/>
      <path fill="url(#cb-tower)" d="M71 117h20v33H71zm154-33h17v22h-17zm130-27h11v39h-11zm-59 37h17v25h-17zm145-14h9v23h-9z"/>
      <path d="M365 111h20v34h-20zm25-7h29v40h-29zm37 5h21v37h-21Z" fill="url(#cb-tower)"/>
      <!-- Three-flats behind the elevated tracks. Their rooftops emerge as the train passes. -->
      <path d="M70 156v-26h34v-7h24v11h18v-27h14v-5h18v9h36v14h17V99h25v12h32v14h22v-18h48v8h15v-9h32v18h41v-12h23v44Z" fill="#947660"/>
      <path d="M112 129h14v20h-14zm42-11h52v32h-52zm83-14h14v46h-14zm20 11h27v35h-27zm58 0h38v35h-38zm65-4h18v39h-18zm34 17h30v22h-30Z" fill="url(#cb-tower)"/>
      <path d="M80 147h79v-8h23v9h26v-10h19v11h74v-14h28v4h31v-8h17v14h70v-12h18v19H80Z" fill="#537d71"/>
      <g stroke="#4c4234" stroke-width="1.7" class="city-birds">
        ${motion('translate', 26, ['0 0','18 -3','0 -9','-18 -3','0 0'])}
        <path d="M56 65q6-1 11 5 2-7 10-8m-1-14q6 0 9 4 2-5 7-6m224-26q5 0 8 5 3-6 11-7m-2 19q4-2 8 2 1-4 5-6"/>
      </g>`;
  }

  const rollingStock = `
    <g id="cb-seat">
      <rect width="16" height="16" rx="2" fill="#fbd58b" stroke="#2d3f3c" stroke-width="2"/>
      <path d="M1 1h14v3H1Z" fill="#ee994b"/>
      <path d="M1 14h14" stroke="#b98457" stroke-width="1.9"/>
      <path d="M2 14 9 1" stroke="#fffadc" stroke-width="2.8" opacity=".5"/>
    </g>
    <g id="cb-passenger">
      ${stamp('seat',0,0)}
      <path d="M2 15q0-4 4-4-3-6 1-6 4 0 3 6 4 1 4 4Z" fill="#81654a"/>
      <path d="M2 14 9 1" stroke="#fffadc" stroke-width="2.8" opacity=".35"/>
    </g>
    <g id="cb-reader">
      ${stamp('seat',0,0)}
      <path d="M5 15q1-4 4-4-5-5 0-6 4-4 5-1l-1 3v8ZM4 15l-2-5 3 1 2 4Z" fill="#57473d"/>
    </g>
    <g id="cb-doors">
      <rect width="21" height="34" rx="2" fill="#e2c19a" stroke="#3e423a" stroke-width="1.2"/>
      <path fill="#325955" d="M2 4h6v14H2zm11 0h6v14h-6z"/>
      <path d="M3 14 7 6m7 7 4-8" stroke="#73a49a" stroke-width="1.5"/>
      <path stroke="#bb4421" stroke-width="5" d="M0 23h21"/>
      <path d="M10.5 0v34" stroke="#493e33" stroke-width="1.2"/>
    </g>
    <g id="cb-coach">
      <path fill="#213b38" d="M-2 19h145v24H-2zm7 24h130v5H5zm24-3h81v11H29Z"/>
      <path fill="#fff2cc" stroke="#293c38" stroke-width="1.8" d="M0 42V8q0-8 9-8h120q9 0 9 8v34Z"/>
      <path d="M.5 6q0-6 8-6H130q7 0 7 6Z" fill="#78928a" stroke="#243d39" stroke-width="1.6"/>
      <path fill="#364d45" d="M21-1l4-4h23l5 4zm67 0 3-4h24l4 4Z"/>
      <path d="M1 9h136" stroke="#ce5627" stroke-width="2"/>
      <path d="M1 31h136" stroke="#cf4c24" stroke-width="5.5"/>
      <path d="M1 36h136M1 39h136" stroke="#b49372"/>
      ${stamp('reader',5,11)}${stamp('passenger',51,11)}
      ${stamp('seat',71,11)}${stamp('passenger',117,11)}
      ${stamp('doors',25,8)}${stamp('doors',92,8)}
      ${[19,119].map(x => `<g transform="translate(${x} 47)">
        <path fill="#162d2c" d="M-12-4h24v6h-24Z"/>
        <circle cx="-7" r="4.6" fill="#152826"/><circle cx="7" r="4.6" fill="#152826"/>
        <path d="M-7 0H7" stroke="#967b59" stroke-width="2"/>
      </g>`).join('')}
    </g>`;

  function railway() {
    return `
      <!-- Suspension cables, tower and roadway of the Ben Franklin Bridge. -->
      <g transform="translate(548 58)" stroke="#4d7879">
        <path d="M-27 47Q-6 45 0 0q13 49 51 48m-79 8h87" stroke-width="2"/>
        <path d="M-2 65V0h7v65M-2 3h7m-7 9h7m-7 9h7m-7 9h7m-7 9h7" stroke-width="2.4"/>
        <path d="M-10 33v18m22-29v30m9-17v17m9-10v10m9-8v8m9-5v5"/>
        <path d="M-27 51h84" stroke-width="3.5"/>
      </g>
      <g transform="translate(31 114) rotate(-2.4)">
        <clipPath id="cb-rails"><path d="M0-8h446v64H0Z"/></clipPath>
        <g clip-path="url(#cb-rails)">
          <g class="city-train">
            ${motion('translate', 20, [-446,-14,-1,-1,20,891].map(x => points(x,0)), [0,.29,.34,.41,.47,1], 5.7)}
            ${repeat(6, i => stamp('coach', -428 + i * 142, 0))}
            <path fill="#cb5525" d="M-428 7h6v34h-6Z"/>
            <g transform="translate(403 0)">
              <path d="M-3 0h8q9 0 12 10l7 24q2 8-6 8H-2Z" fill="#cc5026" stroke="#243835" stroke-width="2"/>
              <path d="M-2 6h14q3 0 4 4l5 18H-2Z" fill="#203b39"/>
              <path d="M3 11h11l4 14H3Z" fill="#76a297"/>
              <path d="M4 21 10 11" stroke="#c8dac6" stroke-width="2"/>
              <circle cx="16" cy="34" r="4" fill="#ffed9b" stroke="#662e1e" stroke-width="1.7"/>
              <path d="M-1 43h23v4H-1Z" fill="#233b37"/>
            </g>
          </g>
        </g>
        <path d="M-7 52h477v5H-7Z" fill="#784333" stroke="#34392e" stroke-width="2"/>
        <path fill="#274744" d="M-6 58h470v3H-6zm6 13h463v5H0Z"/>
        <path d="${repeat(17, i => `M${i * 27} 59l13.5 13 13.5-13`)}" stroke="#274744" stroke-width="3.8"/>
        <path d="M-4 55h470M-3 73h466" stroke="#e6ae71" stroke-width="1"/>
        <path d="M4 58h440" stroke="#f2d098" stroke-width="1.8" stroke-dasharray="0 9"/>
      </g>`;
  }

  const architecture = `
    <g id="cb-window">
      <path fill="#ffe0a4" d="M0 26V9C0-3 18-3 18 9v17Z"/>
      <path fill="#285253" d="M2 26V9C2 0 16 0 16 9v17Z"/>
      <path d="M2 10h9L2 24Z" fill="#739282"/>
      <path d="M2 9h14M9 3v22" stroke="#f7c285" stroke-width="1.35"/>
      <path d="M-2 25h22v3H-2Z" fill="#ffdfaa"/>
      <path d="M-1 28h20v2H-1Z" fill="#784029"/>
    </g>
    <g id="cb-brownstone">
      <path d="M461 101h83v196h-83Z" fill="#b7613e" stroke="#773f29" stroke-width="2"/>
      <path d="M461 101h83v196h-83Z" fill="url(#cb-brick)"/>
      <path d="M544 101l23 13v182h-23Z" fill="#713e2f"/>
      <path d="M551 132l10 5v20l-10-5Zm0 37 10 5v20l-10-5Z" fill="#3c3e32"/>
      <path d="M544 101l23 13v182h-23Z" fill="url(#cb-hatch)"/>
      <path d="M461 105h83v7h-83Z" fill="#874529"/>
      ${repeat(3,i => repeat(3, j => stamp('window',467+j*26,119+i*39,.94)))}
      <path d="M459 101h87v6h-87Z" fill="#f6ca95" stroke="#783421" stroke-width="1.6"/>
      <path d="M457 96h90v5h-90Z" fill="#e29561" stroke="#783421" stroke-width="1.6"/>
      <path d="M461 107h81" stroke="#552e26" stroke-width="3" stroke-dasharray="1 6"/>
      <path d="M547 96l22 14v7l-22-11Z" fill="#8c3c2b"/>
      <!-- Roof tank -->
      <g transform="translate(500 96)">
        <path d="M-15 0v-15L14 0v-15L-15 0m14-13V0" stroke="#314542" stroke-width="2.4"/>
        <path d="M-18-43h36v30h-36Z" fill="#b96039" stroke="#673e2e" stroke-width="1.6"/>
        <path d="M-17-43H4v29h-21Z" fill="#e3a464"/>
        <path d="M-12-43v28m5-28v28m5-28v28m5-28v28m5-28v28m5-28v28" stroke="#9b5530"/>
        <path d="M-19-38h38m-38 10h38m-38 10h38m-40 5h42" stroke="#454338" stroke-width="1.9"/>
        <path d="M-22-43 0-57l22 14Z" fill="#2c524c" stroke="#26423f" stroke-width="2"/>
        <path d="M-19-44-1-55l6 11Z" fill="#537b6a"/>
        <path d="M-27 0v-46m4 46v-46m-4 4h4m-4 7h4m-4 7h4m-4 7h4m-4 7h4m-4 7h4" stroke="#4b4838" stroke-width="1.4"/>
      </g>
      <!-- Fire stairs -->
      <g transform="translate(497 143)" stroke="#263f3e">
        ${repeat(3,i => `<g transform="translate(0 ${i * 39})">
          <path d="M-2 3h44M0 2v-12h40V2M4 3v5l32 34m3-3L6 5" stroke-width="2.2"/>
          <path d="M3-10v12m5-12v12m5-12v12m5-12v12m5-12v12m5-12v12m5-12v12m5-12v12"/>
        </g>`)}
      </g>
    </g>
    <g id="cb-bulb">
      <path d="M0 0v12" stroke="#4b3228" stroke-width="1.6"/>
      <circle cy="15" r="9" fill="#ffdd7c" opacity=".2"/>
      <circle cy="15" r="3.2" fill="#fff7ae"/>
      <path d="M-8 15q2-6 8-6t8 6Z" fill="#313c34"/>
    </g>
    <g id="cb-roll">
      <path fill="#c15224" stroke="#79301d" stroke-width="1.5"
        d="M-14-2q0-10 14-11T14 0v4q-2 10-14 10-14 0-14-11Z"/>
      <ellipse cy="-1" rx="13.6" ry="11.9" fill="#f5a646" stroke="#ffe0a5" stroke-width="1.7"/>
      <path d="M-10 5C-17-7-1-15 8-8 17 1 5 12-4 7-13 2-6-9 2-6 9-4 5 5 0 3-3 2-2-1 0-1"
        stroke="#893418" stroke-width="2.7"/>
      <path d="M-9-6q6-7 15-3m-10 4q4-3 8 0M-12 4v4m5 1v4m12-4v3" stroke="#fff1c1" stroke-width="1.8"/>
    </g>
    <g id="cb-door">
      <path d="M0 0h31v58H0Z" fill="currentColor" stroke="#2c3730" stroke-width="2"/>
      <path fill="url(#cb-glass)" stroke="#ffdda3" stroke-width="1.6" d="M4 5h23v35H4Z"/>
      <path fill="url(#cb-gleam)" d="M4 5h23v35H4Z"/>
      <path stroke="#ffe3a6" d="M5 45h21v9H5Z" opacity=".48"/>
      <path d="M15 8v29M4 17h23M25 27v7" stroke="#ffdc93" stroke-width="1.5"/>
      <path d="M10 24l5-4 5 4" stroke="#2a332d"/>
      <path d="M8 23h14v5H8Z" fill="#fff2bb"/>
      <path d="M1 58h29m-32 3h35" stroke="#2b342f" stroke-width="3"/>
    </g>
    <g id="cb-cup" fill="#ffedbe">
      <path d="M-9-4H8q1 9-5 10h-6q-6-1-6-10ZM-11 7h22l-2 2H-9Z"/>
      <path d="M7-2q9-3 3 4l-4 1" stroke="#ffedbe" stroke-width="2" fill="none"/>
    </g>
    <pattern id="cb-pole" width="10" height="16" patternUnits="userSpaceOnUse">
      <path d="M0 0h10v16H0Z" fill="#fff3ce"/>
      <path d="M-2 11 12 1" stroke="#c7391d" stroke-width="5"/>
      <path d="M-2 19 12 9M-2 3 12-7" stroke="#286178" stroke-width="4"/>
    </pattern>`;

  function awning(x, width, stripes, color, shade) {
    const top = width / stripes;
    const bottom = (width + 12) / stripes;
    return `
      <g transform="translate(${x} 226)">
        <path d="M-5 14h${width + 12}v12H-5Z" fill="#38271c" opacity=".38"/>
        <path d="M0 0h${width}l6 14v4H-6v-4Z" fill="#fff2ca" stroke="${shade}" stroke-width="2"/>
        ${repeat(stripes, i => `
          <path d="M${i * top} 0h${top}l${(i+1)*12/stripes-6} 14H${i * bottom - 6}Z" fill="${i%2 ? '#fff2ca' : color}"/>
          <path d="M${i * bottom - 6} 14h${bottom}v4q-${bottom / 2} 6 -${bottom} 0Z" fill="${i%2 ? '#ecc391' : shade}"/>`)}
        <path d="M0 0h${width}" stroke="${shade}" stroke-width="1.5"/>
      </g>`;
  }

  // The baker sets a roll on the tray, then the customer carries it to the door.
  // These seven poses share one timeline, so the tray always meets a hand.
  function counter() {
    const serve = (property, poses) =>
      motion(property, 10.6, poses, [0,.18,.30,.44,.56,.79,1], 4.35);
    const handoff = (poses, color) => {
      const frames = poses.map(pose => `M${pose}`);
      return `<path d="${frames[0]}" stroke="${color}" stroke-width="4">
        ${serve('d', frames)}
      </path>`;
    };
    return `
      <clipPath id="cb-counter"><path d="M97 237h75v49H97Z"/></clipPath>
      <g clip-path="url(#cb-counter)" class="city-counter">
        <path d="M98 245h75v40H98Z" fill="#f6ae56"/>
        <path d="M98 246h75v7H98Z" fill="#df8143"/>
        <path d="M98 260h73m-73 6h73m-73 6h73" stroke="#ffca72" stroke-width=".9"/>
        <path d="M101 245v7m64-7v7" stroke="#753f26" stroke-width="1.5"/>
        <circle cx="102" cy="252" r="2.8" fill="#fff9b6"/>
        <circle cx="165" cy="252" r="2.8" fill="#fff9b6"/>
        <g class="city-baker">
          ${serve('translate', ['-6 2','-6 2','0 0','3 0','1 0','-5 1','-6 2'])}
          <path d="M104 286q-1-21 7-22h6q5 0 8 22Z" fill="#ffefd0" stroke="#74422a" stroke-width="1.4"/>
          <path d="M108 264v9h12v-9m-13 22 1-12h13l3 12" fill="#9d482d" stroke="#9d482d" stroke-width="1.8"/>
          <g>
            ${serve('rotate', ['14 114 265','14 114 265','-5 114 265','4 114 265','-6 114 265','8 114 265','14 114 265'])}
            <path d="M110 265v-10l9-1 3 5-2 1-1 4h-3v2Z" fill="#b86337" stroke="#68351e" stroke-width="1.2"/>
            <path d="M107 256v-3h12l-2 2h-4q2 5-2 5l-1 3Z" fill="#4e2e23"/>
            <path d="M113 260q3 3 7 0 0 5-4 5l-3-1Z" fill="#492921"/>
            <circle cx="118" cy="257.5" r=".85" fill="#271e1b"/>
            <path fill="#fff7dc" stroke="#843d24" stroke-width="1.2"
              d="M107 255v-4q-6-6 1-7 4-6 8-1 10 0 4 9l-1 2Z"/>
            <path d="M107 251h11m-7-4v4m4-4v4" stroke="#deb687" stroke-width="1.4"/>
          </g>
          <path d="M109 264l8 2 2 3-10-2Z" fill="#bf351d"/>
          ${handoff(['108 268l2 7 8 5','108 268l2 7 8 5','108 268l4 7 10-2','108 268l6 6 12-1',
            '108 268l1 8 6 4','108 268l2 7 8 5','108 268l2 7 8 5'], '#844627')}
          <path d="M108 267l1 5" stroke="#fff6cf" stroke-width="5"/>
        </g>
        <g class="city-customer">
          ${serve('translate', ['41 0','9 1','2 0','0 0','4 0','43 0','41 0'])}
          <path d="M143 286q2-20 11-22 9 0 9 22Z" fill="#22625b" stroke="#133c3d" stroke-width="1.4"/>
          <path d="M150 266v-3q-3 0-4-3l-1-1 3-6h10l-1 13Z" fill="#d68651" stroke="#84381f" stroke-width="1.1"/>
          <path d="M150 256q1 4 4 4-1 7 9 11 6-15-5-18Z" fill="#41272a"/>
          <path d="M145 255q1-10 10-8 5 0 6 10Z" fill="#d24b27"/>
          <path d="M144 254l17 3" stroke="#fff0b1" stroke-width="2.5"/>
          <circle cx="152" cy="260" r="1.1" fill="#fff1ae"/>
          <circle cx="148" cy="257.5" r=".8" fill="#4d291f"/>
          <path d="M149 265l10 2" stroke="#d74620" stroke-width="3"/>
          ${handoff(['155 269l-1 10-8 3','155 269l-1 10-8 3','155 269l-2 9-8 1','155 269l-5 6-12-2',
            '155 269l-2 7-10-2','155 269l-2 7-10-2','155 269l-1 10-8 3'], '#1a4846')}
        </g>
        <g class="city-order">
          ${serve('translate', ['112 293','112 293','124 271','134 271','144 272','182 272','188 293'])}
          <path d="M-9-1h18l-2 4H-7Z" fill="#fff4da" stroke="#81351c"/>
          ${stamp('roll',0,-5,.37)}
        </g>
        <path d="M97 276h75v10H97Z" fill="#e28a43"/>
        ${repeat(5, i => stamp('roll',105 + i * 14.7,281,.36))}
        <path d="M97 276h75m-75 10h75" stroke="#712f21" stroke-width="2"/>
        <path d="M98 242h74v45H98Z" fill="url(#cb-gleam)" opacity=".4"/>
      </g>`;
  }


  function bakery() {
    return `
      <path d="M84 160h141v137H84Z" fill="#c2623c" stroke="#7b3727" stroke-width="2"/>
      <path d="M84 160h141v137H84Z" fill="url(#cb-brick)"/>
      <path d="M84 161H72L52 175v121h32Z" fill="#85462f"/>
      <path d="M84 161H72L52 175v121h32Z" fill="url(#cb-hatch)"/>
      <path d="M82 163h143v9H82Z" fill="#8a3c2b"/>
      <path d="M80 158h149v6H80Z" fill="#ffcc91" stroke="#753524" stroke-width="2.5"/>
      <path d="M85 168h137" stroke="#d98852" stroke-width="2.7" stroke-dasharray="1 6"/>
      ${[96,122,166,192].map(x => stamp('window',x,175,.91)).join('')}
      <!-- Chicago's two blue stripes and four six-pointed red stars. -->
      <g transform="translate(153 179) scale(.89)">
        <path d="M-17-1h34v18h-34Z" fill="#fff6db" stroke="#783522" stroke-width="1.4"/>
        <path d="M-16 2h32m-32 12h32" stroke="#66a8c3" stroke-width="3"/>
        ${repeat(4, i => `<path transform="translate(${-11.7 + i * 7.8} 8)" fill="#cf4024"
          d="M0-3.8 1-1.6 3.4-2 2 0 3.4 2 1 1.6 0 3.8-1 1.6-3.4 2-2 0-3.4-2-1-1.6Z"/>`)}
      </g>
      <path d="M83 204h142v94H83Z" fill="#a13e25" stroke="#5f3024" stroke-width="2"/>
      <path d="M92 232h124v61H92Z" fill="#713022"/>
      <path d="M97 234h75v53H97Z" fill="url(#cb-glow)" stroke="#fed08f" stroke-width="2"/>
      ${counter()}
      <g color="#ac4224">${stamp('door',178,236)}</g>
      <path d="M87 230v64m133-64v64m-123-4h75" stroke="#f3975c" stroke-width="1.5"/>
      <path d="M82 205h145v22H82Z" fill="#a13820" stroke="#713622" stroke-width="2"/>
      <path d="M84 205h142M86 224h137" stroke="#ffc57b" stroke-width="1.8"/>
      <text x="154" y="220" fill="#fff0cf" font-size="14.5" letter-spacing="2.1">BAKERY</text>
      <path d="M91 215h15m94 0h15m-116-3 4 3-4 3m108-6-4 3 4 3" stroke="#f6bf78" stroke-width="1.3"/>
      <g transform="translate(0 226) scale(1 .68) translate(0 -226)">
        ${awning(86,134,13,'#d45629','#a63b22')}
      </g>`;
  }

  function cafe() {
    return `
      <path d="M225 191h143v106H225Z" fill="#326353" stroke="#193b35" stroke-width="2"/>
      <path d="M225 202h142v7H225Z" fill="url(#cb-hatch)"/>
      <path d="M222 191h149v6H222Z" fill="#254f47" stroke="#193b35" stroke-width="2"/>
      <path d="M225 198h142v4H225Z" fill="#e7b368" stroke="#263f32" stroke-width="1.8"/>
      <path d="M231 207h130v21H231Z" fill="#183e37"/>
      <path d="M235 204h122v23H235Z" stroke="#fcd890" stroke-width="1.3"/>
      <path d="M267 206h58v18h-58Z" fill="#183e37"/>
      <text x="297" y="221" fill="#ffe1a1" font-size="16.5" letter-spacing="3.2">CAFÉ</text>
      <path d="M246 216h13m75 0h13" stroke="#e6bf71" stroke-width="1.6"/>
      <path d="M234 237h127v59H234Z" fill="#132f2d"/>
      <g color="#296253">${stamp('door',238,237)}</g>
      <path d="M275 237h80v45h-80Z" fill="url(#cb-glow)" stroke="#ffce8a" stroke-width="2"/>
      ${stamp('bulb',290,238)}${stamp('bulb',341,238)}
      <path fill="#855138" d="M276 276h7v-12h2v12h10v-7l3 1v6h19v-9h17v9h4v-4h13v4h3v5h-78Z"/>
      <path stroke="#214b3f" stroke-width="3" d="M303 241v40m25-40v40"/>
      <path d="M275 240h80v42h-80Z" fill="url(#cb-gleam)"/>
      <path d="M230 246v46m131-46v46m-86-5h80v5h-80Z" stroke="#8fa57d" stroke-width="1.8"/>
      ${awning(228,136,11,'#35745f','#184838')}
      <g transform="translate(226 222)">
        <path d="M0 2v-25h23" stroke="#263d37" stroke-width="3"/>
        <path d="M0-23q3 10 14 0" stroke="#263d37" stroke-width="2"/>
        <circle r="18.5" fill="#1d4238" stroke="#14362e" stroke-width="2.4"/>
        <circle r="16" stroke="#f2c97f" stroke-width="1.2"/>
        ${stamp('cup',0,1,.93)}
        <path class="city-steam" d="M-4-5q2-2 0-4m5 4q3-2 0-6m5 6q2-2 0-4" stroke="#ffedbe" stroke-width="1.5">
          ${motion('translate', 2.3, ['0 0','0 -2','0 2','0 0'], [0,.47,.53,1])}
          ${motion('opacity', 2.3, [1,0,0,1], [0,.47,.53,1])}
        </path>
      </g>`;
  }

  function barber() {
    return `
      <path d="M368 162h121v135H368Z" fill="#e4a16b" stroke="#783b26" stroke-width="2"/>
      <path d="M368 162h121v135H368Z" fill="url(#cb-brick)"/>
      <path d="M365 160h128v7H365Z" fill="#bd5833" stroke="#6d3829" stroke-width="2"/>
      <path d="M367 168h124v3H367Z" fill="#8d492e"/>
      <path d="M370 164h119" stroke="#f1b67f" stroke-width="2"/>
      ${[380,405,430,455].map(x=>stamp('window',x,175,.91)).join('')}
      <path d="M368 205h122v93H368Z" fill="#f4c791" stroke="#61342c" stroke-width="2.4"/>
      <path d="M366 205h126v24H366Z" fill="#ffebbb" stroke="#5e3b2c" stroke-width="2"/>
      <path d="M368 208h122m-122 18h122" stroke="#a4432d" stroke-width="1.3"/>
      <text x="429" y="222" fill="#703128" font-size="14" letter-spacing="1.9">BARBER</text>
      <path d="M377 217h8m86 0h8" stroke="#9c492d" stroke-width="2.4"/>
      <path d="M377 235h104v59H377Z" fill="#1e3e39"/>
      <path d="M380 237h61v46h-61Z" fill="url(#cb-glass)" stroke="#d56c3f" stroke-width="2"/>
      ${stamp('bulb',394,235)}${stamp('bulb',426,235)}
      <path d="M383 254h21v23h-21Zm33 0h21v23h-21Z" stroke="#ffce85" stroke-width="1.5" fill="#a8906e"/>
      <path d="M389 265h8l3 9h-13zm32 0h8l3 9h-13Z" fill="#ad4426" stroke="#502922" stroke-width="2"/>
      <path d="M384 273h18v5h-18zm32 0h18v5h-18Z" fill="#402d26"/>
      <path d="M393 278v4m32-4v4m-15-44v44" stroke="#383429" stroke-width="2.5"/>
      <path d="M380 237h61v46h-61Z" fill="url(#cb-gleam)"/>
      <g color="#943622">${stamp('door',447,236)}</g>
      <path d="M368 230h122v3H368Z" fill="#a8542f"/>
      <path d="M373 236v57m112-57v57m-105-4h60" stroke="#c47344" stroke-width="2.2"/>
      <g transform="translate(485 241)">
        <path d="M-3 1h14V-6M-3 25h14v5" stroke="#2d3b31" stroke-width="2.6"/>
        <rect x="5" y="-4" width="12" height="34" rx="3" fill="url(#cb-pole)" stroke="#3e3b30" stroke-width="1.7"/>
        <circle cx="11" cy="-10" r="6.3" fill="#fff5cb" stroke="#443a2c" stroke-width="1.6"/>
        <path d="M5-4h12M5 30h12" stroke="#35382e" stroke-width="4"/>
        <path d="M9 0v26" stroke="#fff" stroke-width="2" opacity=".42"/>
      </g>`;
  }

  const garden = `
    <g id="cb-elm">
      <path d="M-9-57q-14 6-21-6-12 1-15-10-13-3-7-16-9-5-4-19-4-12 8-20-1-15 14-20-1-16 15-18 9-17 25-10 18-1 20 21 13 5 10 20 10 8 5 20 10 10-2 24 0 15-14 17-4 18-23 14Z" fill="#225342"/>
      <path d="M-9-57q-14 6-21-6-12 1-15-10-13-3-7-16-9-5-4-19-4-12 8-20-1-15 14-20-1-16 15-18 9-17 25-10 13 0 15 13-12-1-14 12-18 1-14 19-13 4-13 14-15 0-13 16-12 11 7 21 3 12 12 13Z" fill="#61905d"/>
      <path d="M-56-108q-4-12 8-20-1-15 14-20-1-16 15-18 9-17 25-10-12 2-11 13-18 0-16 15-11 1-11 12-12 6-12 22-9-1-12 6" fill="#a2af59"/>
      <path d="M-36-86q-10-16 8-22-1-12 15-14-2-20 14-19 8-14 22-7-16 5-11 24-9-4-16 6-8 1-8 17-10-8-16 4Z" fill="#488259"/>
      <path d="M11-84q-3-16 6-21-1-13 14-18-4 9 3 11-12 1-12 9-7 2-11 19Z" fill="#44805c"/>
      <path d="M-27-74q-33-5-21-48 5-27 24-34 25-34 44-3 27 42 11 64-3 25-26 24Z" fill="url(#cb-dapple)"/>
      <path d="M-7 0q6-8 4-66l-31-39 29 26-9-37 11 28 5-52 1 36 15-18-14 27-1 24 23-27L4-62Q1-8 8 0Z" fill="#503925"/>
      <path d="M-5 0q5-11 4-72l-22-21 20 15-4-23 7 16 1-31 1 49-1 64Z" fill="#a86434"/>
      <path d="M-38-131q-2-6 5-8m4 2q-2-8 6-10m31 17 7-9m7 5q2-9 10-8m-61 69q-3-7-10-6" stroke="#e1c267" stroke-width="2" opacity=".64"/>
      <path d="M-41-157q-6 0-6-6 5 0 6 6m-14 24q-7-2-5-8 7 2 5 8m88 62q-1 6-7 7 1-7 7-7" fill="#5c874c"/>
    </g>
    <g id="cb-plant">
      <path d="M0 0q-23-4-17-12 2-5 13 7Q-18-29-8-25q3 0 7 16 0-26 9-20Q11-28 2-6q16-21 16-11T6-3q21-9 13 0L8 1Z" fill="#28503a"/>
      <path d="M0 1q-14-8-8-15Q-6-15 0 1M4 0q3-18 9-14Q15-10 4 0ZM0-5q-6-22 1-17 4 4-1 17" fill="#80a356"/>
    </g>
    <g id="cb-pot">
      ${stamp('plant',0,-12,.78)}
      <path d="M-10-15h20L7 0H-7Z" fill="#b54928" stroke="#84371d" stroke-width="1.4"/>
      <path d="M-7-13H0L1-1h-6Z" fill="#dc703b"/>
      <path d="M-11-15h22" stroke="#eb8c50" stroke-width="3.5"/>
    </g>
    <g id="cb-flowers">
      ${stamp('plant',-8,-5,.42)}${stamp('plant',4,-6,.48)}${stamp('plant',16,-6,.38)}
      <path d="M-16-10h1m7-3h1m7 2h1m4-5h1m8 5h1m6 4h1" stroke="#ed7839" stroke-width="4.5"/>
      <path d="M-13-8h1m6-2h1m9 1h1m7-5h1m6 2h1" stroke="#ffe09e" stroke-width="3"/>
      <path d="M-17-6h39v5h-39Z" fill="#8a3921"/>
      <path d="M-19-6h42" stroke="#f8c18f" stroke-width="2.2"/>
    </g>
    <g id="cb-lantern">
      <path d="M-5 0v-5h1l1-19h1v-70h4v70h1l1 19h1v5Z" fill="#1c3732"/>
      <path d="M-1-25v-64" stroke="#a6aa71" stroke-width=".8"/>
      <path d="M-4-92h8m-8 8h8M-5-5H5m-9-18h8" stroke="#2c433a" stroke-width="2.4"/>
      <path d="M-6-94-9-111H9L6-94Z" fill="#ffe19a" stroke="#18362e" stroke-width="2"/>
      <path d="M-3-108h6l-2 12h-2Z" fill="#fff8d4"/>
      <path d="M-11-110l8-6 3-6 3 6 8 6Z" fill="#193732" stroke="#193732" stroke-width="1.7"/>
      <path d="M0-117v-5m-7 11H7" stroke="#af9e55" stroke-width="1.6"/>
    </g>
    <g id="cb-board">
      <path d="M0 0h-6l6-30h17l6 30h-5l-2-6H1Z" fill="#914121" stroke="#76321d" stroke-width="1.3"/>
      <path d="M0-30h18l-4 28H-5Z" fill="#70412b" stroke="#f0ac60" stroke-width="1.7"/>
      <path d="M1-28h14l-3 23H-2Z" fill="#213c32"/>
      ${stamp('cup',7,-20,.48)}
      <path d="M2-13h8m-8 3h5" stroke="#ffe7b7" stroke-width="1.3"/>
    </g>
    <g id="cb-bike">
      <path d="M0 0h16l11-14H10Zm16 0L8-20m18 1L34 0" stroke="currentColor" stroke-width="2.2"/>
      <path d="M5-20h7m16 4-3-7h6l1 2" stroke="#182f2e" stroke-width="2.2"/>
      <circle cx="16" r="3.2" fill="#233b38"/>
      <circle r="2" fill="#233b38"/><circle cx="34" r="2" fill="#233b38"/>
    </g>`;

  function pavement() {
    return `
      <path fill="#f5d6a5" d="M43 289h519l41 26-67 5H15Z"/>
      <path fill="#b48557" d="M21 309h568v7H21Z"/>
      <path fill="#e4bf8f" d="M21 308h562l-21-10H49Z"/>
      <path d="M52 303h75l-15 6m107-10-9 10m117-10 4 10m95-12 9 12m60-10 12 10" stroke="#ba845e" stroke-width="1.5"/>
      <path d="M46 297h531M16 309h580" stroke="#8a5a40" stroke-width="1.8"/>
      <path fill="#deb282" d="M20 315h583l-22 4h32l-26 5H469l18 5h36l33 11-27 3H121l-50-5 60-8H67l-31-5h20l-50-6Z"/>
      <path d="M153 326h33m-130-3h49m391 1h52m-466 14h28m418-15h50" stroke="#fce9c8" stroke-width="3"/>
      <path fill="#f1d1a0" d="M157 334h334l47 14H113Z"/>
      <path fill="#fffbf4" d="${repeat(5, i => `M${349 + i * 31} 317h19l${24 + i * 8} 28h-25Z`)}"/>
      <path d="M123 334h46m-35 8h56m331-14h45m-62 21h27m-375 3h139" stroke="#af7249" stroke-width="1.4"/>
      <path d="M43 311h65m77 2h88m136-2h116" stroke="#e6c089" stroke-width="2"/>
      <path d="M70 300h135m43 0h87m6 1h35m47-2h144" stroke="#b57649" stroke-width="3.5"/>
      <path d="M222 151h146v43H222Z" fill="#ead0a6"/>
      <path d="M225 177h141v6H225Z" fill="#91664d"/>
      <path d="M225 185h141" stroke="#d49868" stroke-width="3"/>
    `;
  }

  function street() {
    return `
      ${stamp('flowers',187,203,.78)}
      ${stamp('flowers',398,203,.81)}
      ${stamp('flowers',432,203,.81)}
      <path d="M17 302h77m-37 3h66m386-2h81" stroke="#a76a42" stroke-width="3"/>
      <g transform="translate(58 301) scale(.94 1.14)">${stamp('elm',0,0)}</g>
      <g transform="translate(554 302) scale(-.92 .85)">${stamp('elm',0,0)}</g>
      ${stamp('plant',29,301,.75)}${stamp('plant',45,301,.55)}
      ${stamp('plant',573,302,.75)}${stamp('plant',592,302,.5)}
      <g transform="translate(93 223)">
        <path d="M-8-27h26m-8-1q1 8 8 8" stroke="#3e3226" stroke-width="3"/>
        <g>
          ${motion('rotate', 6, ['0 0 -27','-3 0 -27','0 0 -27','3 0 -27','0 0 -27'])}
          <path d="M-6-26v11m12-11v11" stroke="#3e3226" stroke-width="2.4"/>
          <circle r="19" fill="#96381f" stroke="#563625" stroke-width="2"/>
          <circle r="17" stroke="#ffda99" stroke-width="1.4"/>
          ${stamp('roll',0,0,.98)}
        </g>
      </g>
      ${stamp('lantern',39,306,.87)}
      ${stamp('pot',92,301,.94)}
      ${stamp('pot',228,301,.92)}
      ${stamp('pot',364,301,1.26)}
      ${stamp('board',329,304,.95)}
      <g transform="translate(522 304)">
        <path d="M0 0v-88" stroke="#223a32" stroke-width="3.4"/>
        <path d="M-13-85h26v11h-26Z" fill="#23614b" stroke="#fdf3ce" stroke-width="1.6"/>
        <path d="M-9-80h18m-4-3 4 3-4 3" stroke="#fff3c9" stroke-width="1.7"/>
        <circle cy="-63" r="7" stroke="#fff0cf" fill="#9c3621" stroke-width="1.5"/>
        <path d="M-3.4-63h6.8" stroke="#fff2c8" stroke-width="2"/>
        <path d="M-12 1h51" stroke="#a4693c" stroke-width="3"/>
        <g color="#ffc968" transform="translate(-3 -10) scale(.81)">
          ${wheels(0)}${stamp('bike',0,0)}
        </g>
      </g>`;
  }

  function pedestrians() {
    const woman = walk(1, 1.48, 39, 25);
    const man = walk(-1, 1.21, 43, 27);
    return `
      <!-- Heading home with bread and a phone in hand. -->
      <g class="city-shopper">
        ${across(197, 306, 39 / 1.48)}
        <ellipse cx="-3" cy=".5" rx="20" ry="1.7" fill="#835033"/>
        ${woman.legs}
        <g>${woman.rise}
        <path d="M-11-19h19l1-4-17-8Z" fill="#274c41"/>
        <path d="M-3-45v-8l9-1 2 4 2 2-2 1v3l-5 1 1 6h-9Z" fill="#d6854d" stroke="#73351f" stroke-width=".9"/>
        <circle cx="-5" cy="-56" r="4.2" fill="#39241e"/>
        <path d="M-2-44q-10-11 1-12 7-3 9 5l-6-1-1 4-2-1 2 4Z" fill="#35231f"/>
        <path d="M-3-58q-1-2-5-1" stroke="#ffe7a7" stroke-width="1.4"/>
        <path d="M0-41q-8 0-8 12l-5 11q12 5 23-1L6-34q-1-7-6-7Z" fill="#205d53" stroke="#183c35" stroke-width="1.5"/>
        <path d="M-3-37 -6-23l-3 3m10-16 3 14" stroke="#568a70" stroke-width="2"/>
        <path d="M5-40q0 3-9 1l-8 5-4-2 10-7Z" fill="#f9c35e" stroke="#a24421" stroke-width=".8"/>
        <path d="M17-33l3-6" stroke="#233330" stroke-width="3.1"/>
        <path d="M12-31l5-4" stroke="#d8945b" stroke-width="3.6"/>
        <path d="M1-35l6 7 7-4" stroke="#19463f" stroke-width="5.1"/>
        <g>${motion('rotate', 1.48, ['18 -5 -35','-18 -5 -35','18 -5 -35'])}
        <path d="M-11-26l6-9 3 9" stroke="#f3ca88" stroke-width="1.3"/>
        <path d="M-13-24l-4-10m8 10-2-12" stroke="#9e4e23" stroke-width="4.2"/>
        <path d="M-13-24l-4-10m8 10-2-12" stroke="#ffc067" stroke-width="2.5"/>
        <path d="M-15-27h14l-1 12h-13Z" fill="#ffe2a2" stroke="#7c4227" stroke-width="1.2"/>
        <path d="M-6-26v10" stroke="#de8e48" stroke-width="2"/>
        </g>
        </g>
      </g>
      <!-- An evening dog walk. -->
      <g class="city-walker">
        ${across(468, 313, -43 / 1.21)}
        <ellipse rx="22" ry="2" fill="#895431"/>
        ${man.legs}
        <g>${man.rise}
        <path d="M1-43v-13l-8-1-2 3-2 3 2 1v4h4v6Z" fill="#a65836" stroke="#693717"/>
        <path d="M-7-56q8 0 7 7l2 2 3-9-4-3Z" fill="#231e17"/>
        <path d="M-12-55h16q0-10-9-8-4 1-4 6Z" fill="#244b43" stroke="#1c3933" stroke-width="1.5"/>
        <path d="M-7-57h9" stroke="#588a66" stroke-width="1.4"/>
        <path d="M-9-49q2 1 4-1v-3l4 2-1 5-6 1Z" fill="#30221b"/>
        <path d="M-3-43q-6 0-6 9l-2 10 19 1-3-14q-1-6-8-6Z" fill="#be4324" stroke="#6d2f21" stroke-width="1.5"/>
        <path d="M-4-40v16m-3-7h12" stroke="#ef8e47" stroke-width="1.8"/>
        <path d="M-6-43q4-2 9 0" stroke="#ffc465" stroke-width="3.2"/>
        <path d="M-6-38l-5 9-9 1" stroke="#963220" stroke-width="5"/>
        <path d="M-19-28h-3" stroke="#a66336" stroke-width="4.2"/>
        <g>${motion('rotate', 1.21, ['-11 2 -38','24 2 -38','-11 2 -38'])}
        <path d="M12-24v3" stroke="#a66336" stroke-width="4.2"/>
        <path d="M2-38l6 8 4 6" stroke="#df5b30" stroke-width="5.3"/>
        <path d="M8-18q4-7 8 0" stroke="#2b3c32" stroke-width="1.6"/>
        <path d="M4-18h16v11H4Z" fill="#784734" stroke="#342b23" stroke-width="1.5"/>
        <path d="M4-17h16l-2 5H6Z" fill="#af6742"/>
        <path d="M12-13v2" stroke="#ffda89" stroke-width="2"/>
        </g>
        </g>
        <path d="M-22-28q-10 25-28 14" stroke="#48352d" stroke-width="1.5">
          ${motion('d', .71, ['M-22-27q-10 25-28 14','M-22-29q-10 24-28 15','M-22-27q-10 25-28 14'])}
        </path>
        <g transform="translate(-47 -1)">
          <ellipse rx="17" ry="1.4" fill="#915f39"/>
          ${dogLegs(.59, 43 / 1.21)}
          <path d="M6-9q9-5 5-9" stroke="#613b24" stroke-width="3.2">
            ${motion('rotate', .45, ['-24 6 -9','16 6 -9','-24 6 -9'])}
          </path>
          <path d="M-14-17h11l1 5h7q6 1 1 6L-7-5l-2-7-6-1Z" fill="#b65f2d" stroke="#713621" stroke-width="1.1"/>
          <path d="M-5-17q7-2 5 4l-4 1Z" fill="#472d23"/>
          <circle cx="-15" cy="-16" r="1.5" fill="#302619"/>
          <path d="M-8-10l6-3" stroke="#1c5e58" stroke-width="2.4"/>
        </g>
      </g>`;
  }

  function cyclist() {
    const speed = 85;
    const period = 1.21;
    return `
      <g class="city-cyclist">
      ${across(232,328,speed)}
      <ellipse cx="18" cy="14" rx="42" ry="2.6" fill="#bc8151"/>
      <g transform="scale(1.12)">
        ${wheels(speed)}
        ${spinPedal(.5, period)}
        <g color="#1c6f68">${stamp('bike',0,0)}</g>
        <path d="M23-23h17l-3 8H26Z" fill="#ad723e" stroke="#81502a" stroke-width="1.3"/>
        <path d="M26-20h12m-11 3h10" stroke="#ffcc76" stroke-width="1.4"/>
        ${spinPedal(0, period)}
        <g>
          ${motion('rotate', period / 2, ['-.8 9 -21','1.1 9 -21','-.8 9 -21'])}
        <path d="M18-38l4-10 7 2v4l1 3-2 1-1 3-5-1-1 4Z" fill="#dc8750" stroke="#6d3d26" stroke-width=".9"/>
        <path d="M19-40q-1-5-6-2-9 4-13-4 6 3 12-2 5-3 9 2l4-2v6l-2-1-1 5Z" fill="#3b271e"/>
        <path d="M17-46q2-9 10-6 5 2 4 7l-9-1-5 2Z" fill="#bd3d22" stroke="#6e2518" stroke-width="1.2"/>
        <path d="M21-49q2-3 4-2m1 2 2-1" stroke="#ffaf60" stroke-width="1.5"/>
        <path d="M19-39q-9 0-16 16l11 4 9-13q3-4-4-7Z" fill="#eba038" stroke="#7c3923" stroke-width="1.7"/>
        <path d="M16-38q-6 0-9 9" stroke="#ffe497" stroke-width="2"/>
        <path d="M18-38q-4 8-11 14" stroke="#6b4530" stroke-width="2"/>
        <path d="M5-20 0-30l6-3 6 10Z" fill="#8f412d" stroke="#5f3924" stroke-width="1.4"/>
        <path d="M2-29l5-2" stroke="#d77242" stroke-width="1.2"/>
        <path d="M18-33l3 8 9 2" stroke="#8a471f" stroke-width="5.5"/>
        <path d="M18-34l3 8 9 2" stroke="#f7be58" stroke-width="4.1"/>
        </g>
        <circle cx="31" cy="-23" r="2.2" fill="#a04a2c"/>
      </g>
      </g>`;
  }

  // A separate SVG ID namespace lets previews coexist with the live page.
  let sceneCount = 0;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let userPaused;

  class CinnamonStreet extends HTMLElement {
    connectedCallback() {
      const svg = this.querySelector('.city-scene');
      const control = this.querySelector('button');
      const setPlayback = paused => {
        if (paused) svg.pauseAnimations();
        else svg.unpauseAnimations();
        control.dataset.paused = String(paused);
        control.title = paused ? 'Play street and headline animation' : 'Pause street and headline animation';
        control.setAttribute('aria-label', control.title);
      };
      control.onclick = () => {
        userPaused = !svg.animationsPaused();
        setPlayback(userPaused);
      };
      this.onPreference = () => {
        userPaused = undefined;
        setPlayback(reducedMotion.matches);
      };
      reducedMotion.addEventListener('change', this.onPreference);
      setPlayback(userPaused ?? reducedMotion.matches);
      svg.setCurrentTime(0);
    }

    disconnectedCallback() {
      reducedMotion.removeEventListener('change', this.onPreference);
      this.querySelector('svg')?.pauseAnimations();
    }
  }

  customElements.define('cinnamon-street', CinnamonStreet);
  window.renderCityScene = container => {
    const scene = document.createElement('cinnamon-street');
    scene.innerHTML = `
      <svg class="city-scene" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 360"
        fill="none" stroke-linejoin="round" stroke-linecap="round" role="img"
        aria-label="Chicago and Philadelphia share a skyline. A baker serves a cinnamon roll as commuters pass by on foot, by bicycle and on an elevated train.">
        <defs>${inks}${rollingStock}${architecture}${garden}</defs>
        ${skyline()}${pavement()}${railway()}${stamp('brownstone',0,0)}
        ${bakery()}${cafe()}${barber()}${street()}
        <g mask="url(#cb-sidewalk)">${pedestrians()}${cyclist()}</g>
      </svg>
      <button type="button" class="city-playback">
        <svg viewBox="0 0 20 20" width="18" height="18" fill="currentColor" aria-hidden="true">
          <path class="city-play" d="M5 3q0-1.3 1.4-.6l11 6.6q1 .8 0 1.8l-11 6.8Q5 18.3 5 17Z"/>
          <path class="city-pause" d="M4 3h4v14H4Zm8 0h4v14h-4Z"/>
        </svg>
      </button>`.replaceAll('cb-', `cb-${++sceneCount}-`);
    container.replaceChildren(scene);
  };
})();
