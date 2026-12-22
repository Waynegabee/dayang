// react: hitHead hitL hitGut hitLeg stagger kdBack kdSpin kdFront | heavy = can close out a fight
export const MOVES = {
  jab: { n: '刺拳', dmg: 3, r: 1.2, react: 'hitHead', kb: 0.5, s: 'punch_l' }, cross: { n: '直拳', dmg: 4, r: 1.25, react: 'hitHead', kb: 0.7, s: 'punch_l' }, hook: { n: '勾拳', dmg: 5, r: 1.15, react: 'hitL', kb: 0.6, s: 'punch_l' },
  bodyhook: { n: '腹部勾拳', dmg: 5, r: 1.15, react: 'hitGut', kb: 0.5, s: 'punch_h' }, palm: { n: '掌底', dmg: 3, r: 1.2, react: 'hitHead', kb: 0.5, s: 'punch_l' }, elbow: { n: '橫肘', dmg: 5, r: 1.1, react: 'hitL', kb: 0.5, s: 'punch_h' },
  headbutt: { n: '頭槌', dmg: 7, r: 1.1, react: 'stagger', kb: 1.4, s: 'punch_h' }, chop: { n: '手刀', dmg: 4, r: 1.2, react: 'hitHead', kb: 0.6, s: 'punch_l' }, forearm: { n: '前臂撞擊', dmg: 5, r: 1.15, react: 'hitL', kb: 0.7, s: 'punch_h' },
  lowkick: { n: '低掃腿', dmg: 4, r: 1.3, react: 'hitLeg', kb: 0.3, s: 'kick' }, knee: { n: '膝撞', dmg: 7, r: 1.15, react: 'hitGut', kb: 1.0, s: 'kick' }, teep: { n: '前蹬', dmg: 7, r: 1.45, react: 'stagger', kb: 3.2, s: 'kick' },
  overhand: { n: '掄拳', dmg: 13, r: 1.35, react: 'kdSpin', kb: 1.6, s: 'punch_h', heavy: 1 }, uppercut: { n: '上勾拳', dmg: 12, r: 1.15, react: 'kdBack', kb: 1.8, s: 'punch_h', heavy: 1 }, roundhouse: { n: '高掃腿', dmg: 13, r: 1.4, react: 'kdSpin', kb: 1.5, s: 'kick', heavy: 1 },
  axe: { n: '雙拳下砸', dmg: 13, r: 1.3, react: 'kdFront', kb: 0.3, s: 'punch_h', heavy: 1 }, sidekick: { n: '側踢', dmg: 11, r: 1.45, react: 'stagger', kb: 4.4, s: 'kick', heavy: 1 }, bigboot: { n: '正面大腳', dmg: 12, r: 1.45, react: 'kdBack', kb: 3.6, s: 'kick', heavy: 1 },
  lariat: { n: '金臂勾', dmg: 14, r: 1.35, react: 'kdBack', kb: 1.8, s: 'punch_h', heavy: 1 }, flyknee: { n: '飛膝', dmg: 13, r: 1.6, react: 'kdBack', kb: 2.4, s: 'kick', heavy: 1 }, sweep: { n: '掃堂腿', dmg: 9, r: 1.45, react: 'kdBack', kb: 0.6, s: 'kick', heavy: 1 },
  dashpunch: { n: '衝刺重拳', dmg: 10, r: 1.7, react: 'stagger', kb: 3.4, s: 'punch_h', heavy: 1 }, dropkick: { n: '飛身雙腳踢', dmg: 15, r: 1.7, react: 'kdBack', kb: 4.2, s: 'kick', heavy: 1 },
  stomp: { n: '踩踏', dmg: 6, r: 1.25, react: 'ground', kb: 0, s: 'kick' }, gpunch: { n: '地面重拳', dmg: 8, r: 1.2, react: 'ground', kb: 0, s: 'punch_h', heavy: 1 }, getUpKick: { n: '起身踢', dmg: 6, r: 1.4, react: 'kdBack', kb: 0.8, s: 'kick' },
  swing: { n: '揮擊', dmg: 9, r: 1.5, react: 'hitL', kb: 1.2, s: 'punch_h', wep: 1, heavy: 1 }, overswing: { n: '劈頭', dmg: 15, r: 1.5, react: 'kdFront', kb: 0.6, s: 'punch_h', wep: 1, heavy: 1 },
};
export const THROWS = {
  hiptoss: { n: '過肩摔', dmg: 17 }, reap: { n: '大外割', dmg: 15 }, suplex: { n: '後橋背摔', dmg: 20 }, chokeslam: { n: '鎖喉砸地', dmg: 18 }, kneeface: { n: '抓頭膝頂', dmg: 16 }, tossaside: { n: '甩飛', dmg: 14 },
  gutshots: { n: '貼身三連發', dmg: 17 }, spinhook: { n: '推開迴旋拳', dmg: 16 }, kneestorm: { n: '箍頸連膝', dmg: 19 }, elbowdrop: { n: '跳砸肘', dmg: 16 }, clinchKnee: { n: '箍頸膝', dmg: 4 }, mount: { n: '騎乘連打', dmg: 13 },
  wallface: { n: '撞牆', dmg: 21 }, through: { n: '砸爛攤子', dmg: 23 }, shutter: { n: '拉鐵門', dmg: 26 },
};
export const STYLES = {
  brawl: { n: '街鬥', chain: ['jab', 'hook', 'headbutt'], heavy: 'overhand', fwd: 'bigboot', dash: 'dashpunch', a: 'kneeface', b: 'tossaside', perk: '傢伙打得更痛、更耐用', d: '沒有章法，但是有椅子。' },
  box: { n: '拳擊', chain: ['jab', 'cross', 'bodyhook', 'hook'], heavy: 'uppercut', fwd: 'overhand', dash: 'dashpunch', a: 'gutshots', b: 'spinhook', perk: '輕擊多一段、出拳更快', d: '貼著打，打到對方忘記自己姓什麼。' },
  muay: { n: '泰拳', chain: ['lowkick', 'elbow', 'knee'], heavy: 'roundhouse', fwd: 'flyknee', dash: 'flyknee', a: 'kneestorm', b: 'elbowdrop', perk: '對方格擋也會扣血', d: '八個地方可以打人，八個都用上。' },
  wrestle: { n: '摔角', chain: ['chop', 'forearm', 'headbutt'], heavy: 'axe', fwd: 'lariat', dash: 'dropkick', a: 'suplex', b: 'chokeslam', perk: '摔技和場景傷害提高', d: '先抱住，再決定要丟去哪裡。' },
  judo: { n: '柔道', chain: ['palm', 'lowkick', 'elbow'], heavy: 'sidekick', fwd: 'sweep', dash: 'dropkick', a: 'hiptoss', b: 'reap', perk: '反制時機放寬', d: '你越用力，飛得越遠。' },
};
export const FIN = { platter: '整尾上桌', receipt: '斤斤計較', overhaul: '全車大保養', icepick: '碎冰十八拳', fryer: '回鍋再炸', claw: '保證夾取', drumroll: '三通鼓', rent: '漲租' };
export const STYLE_FIN = { brawl: 'overhaul', box: 'icepick', muay: 'fryer', wrestle: 'platter', judo: 'receipt' };
export const WEAPONS = { stool: { n: '塑膠凳', dmg: 1.0, uses: 3, s: 'stool' }, broom: { n: '竹掃把', dmg: 0.9, uses: 4, s: 'broom' }, wok: { n: '鐵鍋', dmg: 1.3, uses: 3, s: 'wok' } };
// moves available to a fighter given main + secondary style
export function kit(main, sub) { const m = STYLES[main], s = STYLES[sub] || m; return { main, sub, chain: m.chain, heavy: m.heavy, dash: m.dash, a: m.a, fwd: s.fwd, b: s === m ? m.b : s.b, perk: (k) => (main === k ? 1 : sub === k ? 0.5 : 0) }; }
