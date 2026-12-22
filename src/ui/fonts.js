import disp from '../../assets/fonts/web/display.woff2?url'; import body from '../../assets/fonts/web/body.woff2?url';
export const fontsReady = Promise.all([new FontFace('WDXL Lubrifont TC', `url(${disp})`), new FontFace('Noto Sans TC', `url(${body})`, { weight: '400 600' })].map((f) => f.load().then((g) => document.fonts.add(g)).catch(() => 0)));
