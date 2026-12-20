// A tiny engraved observatory. Generate the repeated linework once, without a canvas loop.
function observatory() {
  const repeat = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join("");
  const spire = (x, y, s) =>
    `<g transform="translate(${x} ${y}) scale(${s})" fill="#131e32" stroke="#bcaa8b" stroke-width=".96"><path d="M-12 265L-8 0Q-11 -14 0 -26Q11 -14 8 0L12 265ZM0 -25V-40M-12 0H12M-13 25H13M-13 30H13M-13 74H13M-13 78H13"/>${repeat(5, (i) => `<path d="M${i * 3 - 6} 4v18m0 11v37m0 12v156"/>`)}</g>`;
  return `<svg aria-hidden="true" viewBox="0 0 650 420" class="sky">
<defs>
<radialGradient id="halo"><stop stop-color="#e8ba72" stop-opacity=".23"/><stop offset="1" stop-color="#22233b" stop-opacity="0"/></radialGradient>
<linearGradient id="dome"><stop stop-color="#d9b47d"/><stop offset=".42" stop-color="#825d46"/><stop offset="1" stop-color="#131d31"/></linearGradient>
<linearGradient id="haze" x2="0" y2="1"><stop stop-color="#10192a" stop-opacity="0"/><stop offset="1" stop-color="#0b1220"/></linearGradient>
<pattern id="shade" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 0L4 4" stroke="#efcea0" stroke-width=".6"/></pattern>
<pattern id="arches" width="27" height="64" patternUnits="userSpaceOnUse"><path fill="#101929" stroke="#c8a675" d="M3 63V20Q3 10 13.5 5Q24 10 24 20V63ZM7 63V19L13.5 11L20 19V63Z"/><path d="M11 63V23H16V63Z" fill="#dbb275" opacity=".52"/></pattern>
</defs>
<ellipse cx="331" cy="241" rx="306" ry="231" fill="url(#halo)"/>
<g fill="none" stroke="#dabe8b" stroke-width=".72">
<circle cx="332" cy="246" r="207" opacity=".5"/><circle cx="332" cy="246" r="197" opacity=".23"/><circle cx="332" cy="246" r="169" opacity=".46" stroke-dasharray="1 5"/>
<g class="revolve">${repeat(144, (i) => `<path d="M332 37v${i % 6 ? 4 : 11}" transform="rotate(${2.5 * i} 332 246)" opacity=".62"/>`)}<circle cx="124" cy="246" r="5" fill="#edcf99"/></g>
<ellipse cx="332" cy="246" rx="307" ry="83" transform="rotate(-24 332 246)" opacity=".56"/>
<ellipse cx="332" cy="236" rx="277" ry="81" transform="rotate(24 332 236)" opacity=".35"/>
<path d="M47 246H620M332 15V362" opacity=".39" stroke-dasharray="3 5"/></g>
<g fill="#f8d493">${repeat(89, (i) => `<circle cx="${((i * 541) % 573) + 36}" cy="${((i * i * 71 + 11) % 249) + 27}" r="${i % 9 === 0 ? 1.6 : 0.74}"/>`)}
<path d="M445 93a32 32 0 1 0 32 48A36 36 0 0 1 445 93" />
${repeat(6, (i) => `<path class="star" style="animation-delay:-${i * 0.8}s" transform="translate(${[129, 222, 552, 389, 280, 492][i]} ${[155, 99, 210, 45, 157, 197][i]})" d="M0 -12Q1 0 9 0Q1 0 0 12Q-1 0 -9 0Q-1 0 0 -12"/>`)}</g>
<g opacity=".52" fill="#182137" stroke="#b79364" stroke-width=".6">${repeat(24, (i) => `<path d="M${47 + 24 * i} 392v-${35 + ((i * 29) % 52)}q14 -29 28 0V392Z"/>`)}</g>
${spire(131, 251, 0.85)}${spire(537, 251, 0.85)}${spire(211, 211, 1.05)}${spire(453, 211, 1.05)}
<g fill="#192338" stroke="#e9bf82" stroke-width="1">
<path d="M88 320H576V390H88Z"/><path fill="url(#arches)" d="M88 320H576V387H88Z"/>
<path d="M244 384V287H420V384ZM238 287H426V278H238Z"/>
<path d="M252 278V247H412V278Z" fill="url(#shade)"/>
<path d="M252 246C222 184 307 161 332 129C357 161 442 184 412 246Z" fill="url(#dome)"/>
${repeat(25, (i) => {
  let a = i - 12;
  return `<path d="M332 129C${332 + 2 * a} 161 ${332 + 9.3 * a} 184 ${332 + 6.65 * a} 246" fill="none" stroke-width=".75"/>`;
})}
<path d="M247 247H417V253H247ZM243 294H421M332 130V89M322 134H342M320 138H344"/><circle cx="332" cy="114" r="4" fill="#e9bf82"/>
<path d="M252 300H412V384H252Z" fill="url(#arches)"/>
<path d="M305 387V329Q305 310 332 300Q359 310 359 329V387Z" fill="#0d1422"/>
<path d="M311 387V330Q311 314 332 306Q353 314 353 330V387Z" fill="url(#shade)"/>
<path d="M60 387H605M74 392H585M24 397H627M117 402H550"/>
</g>
<path d="M0 344H650V421H0Z" fill="url(#haze)"/></svg>`;
}
