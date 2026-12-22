import { patterns as PT, tattoos as TT, decal } from '../world/textures.js';
// power / speed / tough are 1-10. style = main, sub = secondary (see styles.js). mug = how the portrait is held (radians; blink, strain, jaw 0-1)
export const ROSTER = [
  { id: 'tuna', name: '阿鮪', job: '魚販', stall: '順發魚行', style: 'wrestle', sub: 'brawl', power: 9, speed: 5, tough: 10, finisher: 'platter', finName: '整尾上桌', color: '#2f7f8c', voice: 'n_tuna',
    line: '魚要趁新鮮，人要趁還站著。', win: '下一尾。',
    mug: { turn: 0.26, nod: 0.07, look: -0.05, tilt: 0.02, strain: 0.45, blink: 0.12 },
    look: () => ({ height: 1.06, bulk: 0.95, muscle: 0.5, belly: 0.55, skin: '#b97a50', face: { jaw: 0.95, nose: 0.9, brow: 0.8, chin: 0.7, lips: 0.6 }, brows: { thick: 1, angle: 0.4 }, stubble: true, hair: { type: 'towel', color: '#cfc9ba', color2: '#cfc9ba' }, top: { type: 'tank', color: '#e6e0d0', color2: '#cfc7b3' }, bottom: { type: 'waders', color: '#1f4d57' }, shoes: { type: 'boots', color: '#d9a520', sole: '#6b4a12' }, hands: { type: 'gloves', color: '#c94b2c' }, tattoo: TT.scales() }) },
  { id: 'scale', name: '秤姐', job: '菜攤老闆娘', stall: '秤仔菜攤', style: 'judo', sub: 'wrestle', power: 6, speed: 6, tough: 8, finisher: 'receipt', finName: '斤斤計較', color: '#5c8a3a', voice: 'n_scale',
    line: '欠我的，今天一次算清楚。', win: '零頭就不用找了。',
    mug: { turn: 0.42, nod: -0.05, look: -0.12, tilt: 0.1, strain: 0.2, blink: 0.12 },
    look: () => ({ sex: 'f', height: 0.97, bulk: 0.5, muscle: 0.5, belly: 0.15, skin: '#c99268', face: { jaw: 0.45, nose: 0.4, lips: 0.6, cheek: 0.8 }, brows: { thick: 0.45, angle: 0.8 }, hair: { type: 'bun', color: '#1c1614' }, top: { type: 'tee', color: '#a83a4a', color2: '#7f2836', pattern: null }, apron: { color: '#3d6b3a', color2: '#24401f', rough: 0.85, decal: decal('秤仔', { sub: '現秤現算', fg: '#f3e9c8', size: 140, rect: [0, 1.2, 0.16, 0.1] }) }, bottom: { type: 'jeans', color: '#2d3440' }, shoes: { type: 'sneaker', color: '#d9d3c4', sole: '#a83a4a' }, hands: { type: 'wraps', color: '#ded6c2' }, acc: ['hairpin:#e2b11d', 'earring', 'pencil'] }) },
  { id: 'wrench', name: '扳手', job: '機車行技師', stall: '通達車業', style: 'brawl', sub: 'box', power: 7, speed: 7, tough: 7, finisher: 'overhaul', finName: '全車大保養', color: '#d2691e', voice: 'n_wrench',
    line: '聽聲音就知道，你哪裡鬆了。', win: '修不好，報廢。',
    mug: { turn: 0.5, nod: 0.05, look: -0.2, tilt: 0.14, strain: 0.6, blink: 0.06 },
    look: () => ({ height: 1.0, bulk: 0.5, muscle: 0.75, skin: '#bd8458', face: { jaw: 0.7, nose: 0.6, brow: 0.7 }, brows: { thick: 0.8, angle: 0.7 }, stubble: true, scar: true, hair: { type: 'spike', color: '#171312' }, top: { type: 'tank', color: '#2b2c2e', color2: '#1c1d1f' }, bottom: { type: 'cargo', color: '#b85a1e', color2: '#e8dfc8', tied: true, stripe: true }, shoes: { type: 'boots', color: '#231d19', sole: '#0f0d0c' }, hands: { type: 'gloves', color: '#26282b', cut: true }, acc: ['goggles'], tattoo: TT.gears() }) },
  { id: 'ice', name: '冰塊', job: '製冰廠搬運工', stall: '北極製冰', style: 'box', sub: 'muay', power: 7, speed: 8, tough: 6, finisher: 'icepick', finName: '碎冰十八拳', color: '#5fb0d6', voice: 'n_ice',
    line: '……', win: '退冰了沒？',
    mug: { turn: 0.16, nod: 0.06, look: 0, tilt: 0, strain: 0, blink: 0.26 },
    look: () => ({ height: 1.03, bulk: 0.42, muscle: 1, skin: '#d3a27c', face: { jaw: 0.6, nose: 0.5, brow: 0.9, cheek: 1 }, brows: { thick: 0.5, angle: 0.9, color: '#8f7a55' }, eyes: '#4d6b78', hair: { type: 'fade', color: '#cdbd90' }, bottom: { type: 'boxing', color: '#2a6f9e', color2: '#e9edf0' }, shoes: { type: 'high', color: '#eef1f2', sole: '#2a6f9e', color2: '#2a6f9e' }, hands: { type: 'wraps', color: '#eee8da' }, acc: ['neckTowel:#dfe9ee'] }) },
  { id: 'basil', name: '九層塔', job: '鹽酥雞攤二代', stall: '塔塔鹽酥雞', style: 'muay', sub: 'judo', power: 6, speed: 10, tough: 7, finisher: 'fryer', finName: '回鍋再炸', color: '#e0a22a', voice: 'n_basil',
    line: '要辣不要？不要也會辣。', win: '好了，趁熱吃。',
    mug: { turn: 0.45, nod: 0.02, look: -0.18, tilt: -0.12, strain: 0.35, jaw: 0.1, blink: 0.04 },
    look: () => ({ sex: 'f', height: 0.94, bulk: 0.18, muscle: 0.6, skin: '#d9a57c', face: { jaw: 0.3, nose: 0.3, lips: 0.7, cheek: 0.6 }, brows: { thick: 0.55, angle: 0.6 }, hair: { type: 'twin', color: '#211613', color2: '#3f7a35' }, top: { type: 'hoodie', color: '#e2a62b', decalB: decal('趁熱', { fg: '#7a1f12', size: 190, rect: [0, 1.24, 0.24, 0.13] }), decalF: decal('塔塔', { fg: '#7a1f12', size: 150, rect: [0, 1.29, 0.17, 0.085] }) }, bottom: { type: 'shorts', color: '#26241f', color2: '#e2a62b' }, shoes: { type: 'high', color: '#a5281b', sole: '#efe8d6' }, hands: { type: 'wraps', color: '#a5281b' } }) },
  { id: 'lucky', name: '招財', job: '夾娃娃機店老闆', stall: '再夾一次', style: 'brawl', sub: 'muay', power: 6, speed: 7, tough: 6, finisher: 'claw', finName: '保證夾取', color: '#1f8a70', voice: 'n_lucky',
    line: '投十塊，送你一個教訓。', win: '保夾喔，沒騙你。',
    mug: { turn: 0.38, nod: -0.04, look: -0.06, tilt: 0.13, strain: 0.1, jaw: 0.3, blink: 0.1 },
    look: () => ({ height: 0.99, bulk: 0.45, muscle: 0.35, belly: 0.3, skin: '#c48b5e', face: { jaw: 0.55, nose: 0.75, chin: 0.6 }, brows: { thick: 0.8, angle: 0.3 }, hair: { type: 'slick', color: '#120f0e' }, beard: { type: 'stache' }, top: { type: 'aloha', color: '#1c5c50', pattern: PT.aloha(), pscale: 3.4, bump: 'fine' }, bottom: { type: 'trousers', color: '#e5dcc4', belt: '#5a2d16' }, shoes: { type: 'leather', color: '#5a2616', sole: '#1a100b' }, hands: { type: 'bare' }, acc: ['chain', 'glasses:dark', 'watch'] }) },
  { id: 'drum', name: '鼓王', job: '鼓陣隊長', stall: '震天鼓館', style: 'judo', sub: 'box', power: 8, speed: 5, tough: 8, finisher: 'drumroll', finName: '三通鼓', color: '#b3262b', voice: 'n_drum',
    line: '咚。聽到沒？那是你落地的聲音。', win: '收鼓。',
    mug: { turn: 0.3, nod: -0.02, look: -0.05, tilt: -0.04, strain: 0.9, jaw: 0.75, blink: 0.05 },
    look: () => ({ height: 1.04, bulk: 0.7, muscle: 0.95, skin: '#a9693f', face: { jaw: 0.8, nose: 0.8, brow: 0.7, lips: 0.7 }, brows: { thick: 1, angle: 0.8 }, hair: { type: 'mohawk', color: '#15110f' }, beard: { type: 'full', color: '#1a1412' }, bottom: { type: 'cargo', color: '#1f1c1c', color2: '#b3262b', stripe: true, belt: '#b3262b' }, shoes: { type: 'high', color: '#1a1818', sole: '#b3262b' }, hands: { type: 'wraps', color: '#b3262b' }, acc: ['headband:#b3262b'], tattoo: TT.scales() }) },
  { id: 'landlord', name: '房東', job: '整條街的地主', stall: '收滿滿開發', style: 'box', sub: 'judo', power: 8, speed: 7, tough: 7, finisher: 'rent', finName: '漲租', color: '#c9a227', voice: 'n_landlord', boss: true,
    line: '合約第三條：我說了算。', win: '限三日內搬離。',
    mug: { turn: 0.4, nod: -0.1, look: -0.1, tilt: 0.04, strain: 0.12, blink: 0.24 },
    look: () => ({ height: 1.07, bulk: 0.6, muscle: 0.6, belly: 0.1, skin: '#cf9c78', face: { jaw: 0.8, nose: 0.7, brow: 0.8, chin: 0.9, cheek: 0.9 }, brows: { thick: 0.7, angle: 0.9, color: '#8c8c8c' }, eyes: '#54473a', hair: { type: 'slick', color: '#b9bbbd' }, beard: { type: 'goatee', stache: true, color: '#a9abad' }, top: { type: 'suit', color: '#cfc6b0', color2: '#cfc6b0', inner: '#7a1a20', pattern: PT.pin(), pscale: 4 }, bottom: { type: 'trousers', color: '#e6dfcd', belt: '#3a1c10' }, shoes: { type: 'leather', color: '#3b140f', sole: '#120907' }, hands: { type: 'gloves', color: '#1b1717' }, acc: ['keys', 'watch', 'chain'] }) },
];
export const byId = (id) => ROSTER.find((r) => r.id === id);

export const CUSTOM = {
  build: [{ n: '瘦長', v: { bulk: 0.2, muscle: 0.7, belly: 0, height: 1.05 } }, { n: '結實', v: { bulk: 0.45, muscle: 0.9, belly: 0, height: 1 } }, { n: '壯碩', v: { bulk: 0.8, muscle: 0.8, belly: 0.1, height: 1.04 } }, { n: '福態', v: { bulk: 0.85, muscle: 0.3, belly: 0.8, height: 0.99 } }, { n: '嬌小', v: { bulk: 0.15, muscle: 0.6, belly: 0, height: 0.92 } }],
  skin: ['#e0b08a', '#d09a70', '#b97a50', '#8f5a38', '#633a24'],
  hair: [{ n: '平頭', t: 'buzz' }, { n: '漸層', t: 'fade' }, { n: '刺蝟', t: 'spike' }, { n: '油頭', t: 'slick' }, { n: '龐克', t: 'mohawk' }, { n: '鮑伯', t: 'bob' }, { n: '馬尾', t: 'pony' }, { n: '包頭', t: 'bun' }, { n: '帽子', t: 'cap' }, { n: '毛巾', t: 'towel' }],
  hairColor: ['#171210', '#4a2c1a', '#c9a35a', '#b2342a', '#2d6a78', '#e8e4da'],
  top: [{ n: '打赤膊', v: { type: 'none' } }, { n: '背心', v: { type: 'tank' } }, { n: '短袖', v: { type: 'tee' } }, { n: '帽T', v: { type: 'hoodie' } }, { n: '花襯衫', v: { type: 'aloha', pat: 'aloha' }, price: 300 }, { n: '棒球外套', v: { type: 'jacket', inner: '#e8e2d2' }, price: 500 }, { n: '帆布外套', v: { type: 'jacket', inner: '#26241f', pat: 'tarp' }, price: 800 }],
  bottom: [{ n: '牛仔褲', v: { type: 'jeans' } }, { n: '工作褲', v: { type: 'cargo' } }, { n: '短褲', v: { type: 'shorts' } }, { n: '拳擊褲', v: { type: 'boxing' } }, { n: '迷彩褲', v: { type: 'cargo', pat: 'camo' }, price: 300 }],
  cloth: ['#c8402f', '#e0a22a', '#2f7f6c', '#2c5aa0', '#26282b', '#e6e0d0'],
  hands: [{ n: '空手', t: 'bare' }, { n: '繃帶', t: 'wraps' }, { n: '手套', t: 'gloves' }],
  acc: [{ n: '無', v: [] }, { n: '金項鍊', v: ['chain'], price: 400 }, { n: '墨鏡', v: ['glasses:dark'], price: 200 }, { n: '護目鏡', v: ['goggles'], price: 250 }, { n: '頭帶', v: ['headband:#c8402f'], price: 150 }, { n: '毛巾', v: ['neckTowel'], price: 100 }],
};
export const defaultCustom = () => ({ name: '新來的', sex: 'm', build: 1, skin: 1, hair: 1, hairColor: 0, top: 2, topColor: 0, bottom: 0, bottomColor: 4, hands: 1, acc: 0, style: 'brawl', sub: 'box' });
export function customLook(c) {
  const b = CUSTOM.build[c.build].v, tp = CUSTOM.top[c.top].v, bt = CUSTOM.bottom[c.bottom].v, col = CUSTOM.cloth[c.topColor], bc = CUSTOM.cloth[c.bottomColor];
  const has = (slot, t) => (t && t !== 'none' && t !== 'bare' ? [slot + '_' + t] : []), wear = { sex: c.sex, build: c.build, skin: CUSTOM.skin[c.skin], hair: CUSTOM.hairColor[c.hairColor], top: col, bottom: bc, items: [...has('hair', CUSTOM.hair[c.hair].t), 'brows_' + c.sex, ...has('bottom', bt.pat || bt.type), ...has('top', tp.pat === 'tarp' ? 'tarp' : tp.type), ...has('hands', CUSTOM.hands[c.hands].t), 'shoes_sneaker', ...has('acc', CUSTOM.acc[c.acc].v[0]?.split(':')[0])] }; // names in assets/chars/me.bin
  const pat = (p) => (p === 'aloha' ? PT.aloha() : p === 'tarp' ? PT.tarp() : p === 'camo' ? PT.camo() : null);
  return { ...b, wear, sex: c.sex, skin: CUSTOM.skin[c.skin], face: { jaw: c.sex === 'f' ? 0.35 : 0.6, nose: 0.45, lips: 0.6 }, brows: { thick: c.sex === 'f' ? 0.45 : 0.75, angle: 0.6, color: '#1a1412' }, hair: { type: CUSTOM.hair[c.hair].t, color: ['cap'].includes(CUSTOM.hair[c.hair].t) ? col : CUSTOM.hair[c.hair].t === 'towel' ? '#e8e2d2' : CUSTOM.hairColor[c.hairColor] },
    top: { ...tp, color: tp.pat === 'tarp' ? '#c93a32' : col, color2: tp.type === 'jacket' ? '#e6e0d0' : col, pattern: pat(tp.pat), pscale: 2.4, decalF: tp.type === 'tee' || tp.type === 'hoodie' ? decal('新來的', { size: 120, rect: [0.075, 1.335, 0.1, 0.05], fg: c.topColor === 5 ? '#26282b' : '#f2ead8' }) : null },
    bottom: { ...bt, color: bc, color2: bt.type === 'boxing' || bt.type === 'shorts' ? '#e6e0d0' : bc, pattern: pat(bt.pat), pscale: 2 }, shoes: { type: 'sneaker', color: '#e6e0d0', sole: '#f4f0e6', color2: col }, hands: { type: CUSTOM.hands[c.hands].t, color: CUSTOM.hands[c.hands].t === 'gloves' ? '#26282b' : '#e6dfcc' }, acc: CUSTOM.acc[c.acc].v };
}
