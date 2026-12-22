/** Original skyline illustration. No operational data is encoded here. */
export function Delivery() {
  const towers = [46,74,59,90,113,46,82,54,120,83,61,100,73,54,134,75,106,62,82,113,67,96,158,132,73,92,68,124]
  return <svg className="delivery" aria-hidden="true" viewBox="0 0 600 220" preserveAspectRatio="xMaxYMax meet">
    <defs>
      <radialGradient id="sky" cy=".85" cx=".64" r=".72">
        <stop stopColor="#fa793b"/><stop offset=".48" stopColor="#88484a"/><stop offset="1" stopColor="#192235" stopOpacity="0"/>
      </radialGradient>
      <linearGradient id="sun" x2="0" y2="1"><stop stopColor="#ffbd79"/><stop offset="1" stopColor="#ff6834"/></linearGradient>
      <linearGradient id="fade"><stop stopColor="#161f30"/><stop offset="1" stopColor="#161f30" stopOpacity="0"/></linearGradient>
      <pattern id="windows" width="15" height="14" patternUnits="userSpaceOnUse">
        <path fill="#ffa365" opacity=".57" d="M2 1h3v4H2zM9 8h3v4H9z"/>
      </pattern>
      <g id="wheel">
        <circle r="19" fill="#101623" stroke="#424452" strokeWidth="2"/>
        <circle r="11" fill="#525367"/><circle r="8" fill="#1b2130"/><circle r="3" fill="#a09a9e"/>
      </g>
    </defs>
    <path fill="url(#sky)" d="M0 0h600v220H0z"/>
    <circle cx="372" cy="120" r="84" fill="url(#sun)"/>
    <g fill="#ffbf90" opacity=".31">
      <path d="M236 71q9-8 21-6 17-17 31 0 16-2 22 6zm171-19q16-4 26-2 13-11 24-3 8-3 17 5zM129 113q12-5 23-5 17-21 37-2 18-4 31 7z"/>
      <path d="M250 88h90v1h-90zm151-28h88v1h-88zm-19 14h72v2h-72z"/>
    </g>
    <path d="M228 47q5 0 8 4 1-5 7-6m14-13q4 0 6 3 2-4 6-4m195 45q4-1 7 3 1-4 5-5" stroke="#131c2e" strokeWidth="2" fill="none"/>
    <path d="M60 171L221 130 252 138 310 115 346 126 377 107 465 137 548 110 600 145V220H60Z" fill="#764048" opacity=".64"/>
    {[0,1].map(layer=><g key={layer}>
      {towers.map((h,i)=>{
        const x=i*23 + layer*9
        const y=202 - (layer ? towers[(i+5)%28]*.56 : h*.86)
        return <g key={i} transform={`translate(${x} ${y})`} fill={layer?'#222739':'#4b3544'} opacity={layer?1:.79}>
          <rect width={layer?31:21} height={208-y}/>
          {i%3===1 && <path d="M4 0v-6h6v-12h1v12h6v6"/>}
          {i%4!==1 && <rect x="3" y="5" width="17" height={180-y} fill="url(#windows)" opacity={layer?.7:.36}/>}
        </g>
      })}
    </g>)}
    <g fill="#131c2b">
      <path d="M0 196h600v24H0zM0 169h600v4H0zM0 177h600v1H0z"/>
      {Array.from({length:17},(_,i)=><rect key={i} x={i*39} y="171" width="4" height="27"/>)}
      <path d="M186 198V92q0-13 14-13h10v3h-10q-10 0-10 10v106zm344 0V58q0-14-14-14h-11v4h11q10 0 10 10v140z"/>
      <path d="M199 83h16l-4-5h-11zm316-34h-18l5-6h13z"/>
    </g>
    <path stroke="#ffcb8b" strokeWidth="2" d="M201 84h12m288-34h12"/>
    <path fill="url(#fade)" d="M0 0h265v220H0z"/>
    <g fill="#ffab69" opacity=".54"><path d="M172 211h84v1h-84zm255-4h59v1h-59zm117 5h42v1h-42zM234 150h36v2h-36zm-12 9h54v1h-54z"/></g>
    <g transform="translate(275 37)">
      <ellipse cx="86" cy="163" rx="110" ry="4" fill="#0c1420"/>
      <use href="#wheel" x="32" y="143"/><use href="#wheel" x="144" y="143"/>
      <path d="M133 108l77 23-70-10z" fill="#ffda9d" opacity=".22"/>
      <path d="M93 89h28l7-10 9 3 4 9-8 4 11 46h-6l-16-45H93z" fill="#121929"/>
      <path d="M122 90l-3-16" stroke="#181d26" strokeWidth="3"/><ellipse cx="117" cy="73" rx="6" ry="4" fill="#202839"/>
      <path d="M32 152h69q21 0 25-23l9-16-9-22h-10l3 26-14 23H64l4-30H31z" fill="#0e1726"/>
      <path d="M7 131q2-17 17-23h42q19 0 16 29h26q16-9 9-45l12-2q18 13 10 30l-14 18-13 8H75l-17-9H7z" fill="#fc6429"/>
      <path d="M7 131q27-14 51-11l20 13-19-4-3 7H7zm104 14 11-12 10-35 7 18-15 22z" fill="#c23e20"/>
      <path d="M120 138q10-22 29-17l14 8-6 4q-16-10-34 7z" fill="#ff7b37"/>
      <path d="M6 126l6-7h6l-3 7z" fill="#ffbc75"/>
      <path d="M119 86h17v10h-16z" fill="#ff6926"/><path d="M134 86l6 1 1 9-7 1z" fill="#ffe9aa"/>
      <rect x="26" y="100" width="61" height="11" rx="5" fill="#131a27"/>
      <path d="M54 89h28l23 13-8 25 10 4v5H82l-1-9 4-15-29-6q-8-4-2-17" fill="#182133"/>
      <path d="M53 90l30 9 13 8-9 21" stroke="#394053" strokeWidth="3" fill="none"/>
      <path d="M74 49l10 6-6 13-16-7z" fill="#a45132"/>
      <path d="M44 93l6-31q4-14 20-11 14 7 15 18L78 99z" fill="#ff702a"/>
      <path d="M74 60l-8 10 14 12-3 14-27-5 9-24z" fill="#d5461d"/>
      <path d="M72 67l15 19 25 1" fill="none" stroke="#ff883b" strokeWidth="12" strokeLinecap="round"/>
      <path d="M107 85l11-3 5 6-5 4-10-1z" fill="#181d2b"/>
      <path d="M69 51q-11-16 2-26t25 2l3 15-9 14z" fill="#151c2a"/>
      <path d="M64 43q-6-21 13-25 14-3 22 12l-14 4-3 14-13 2z" fill="#ff782d"/>
      <path d="M68 31q4-12 18-9" stroke="#ffb373" strokeWidth="3" fill="none"/>
      <path d="M86 35l13-4 3 9-12 3z" fill="#465468"/><circle cx="77" cy="40" r="4" fill="#1e2430"/>
      <g transform="rotate(7 30 78)">
        <rect x="4" y="53" width="47" height="46" rx="6" fill="#181e2a"/>
        <rect x="5" y="54" width="38" height="42" rx="4" fill="#f56825"/>
        <path d="M5 63h38v4H5z" fill="#bd421e"/>
        <path d="M16 77h16l-2 13H18zm4 1q4-12 8 0" fill="none" stroke="#ffe2bf" strokeWidth="2"/>
      </g>
    </g>
  </svg>
}
