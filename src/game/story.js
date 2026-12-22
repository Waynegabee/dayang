// Nine nights. Every owner you beat hands over their shutter key.
export const NIGHTS = [
  { foe: 'basil', arena: 'night', lv: 0.12, cut: 3, pay: 300, key: '塔塔鹽酥雞', pre: [['me', '這條街還是一樣油。'], ['foe', '你是十七號攤那個阿公的孫子？攤子空三年了，我都拿來堆沙拉油。'], ['me', '油搬走。我要開店。'], ['foe', '老崙的規矩你知道吧，打烊以後，站著的人說了算。']], post: [['foe', '好啦好啦，油我明天搬。鑰匙先給你。'], ['foe', '房東在收鑰匙，全街九把，他拿齊了就拆。你最好比他快。']] },
  { foe: 'lucky', arena: 'night', lv: 0.22, cut: 3, pay: 350, key: '再夾一次', pre: [['foe', '帥哥，十塊一局，保證夾取。'], ['me', '我來拿你的鑰匙。'], ['foe', '那個不在機台裡。不過你可以試試看伸手。']], post: [['foe', '唉，今天爪子太鬆。'], ['foe', '去找扳手。他的鐵門是全街最重的，被夾到會很久都不想吃飯。']] },
  { foe: 'wrench', arena: 'garage', lv: 0.32, cut: 2, pay: 400, key: '通達車業', pre: [['foe', '你阿公的攤車，輪軸是我爸焊的。'], ['me', '那你應該幫我。'], ['foe', '幫啊。先幫你看看哪裡會壞。']], post: [['foe', '骨架不錯，煞車要再練。'], ['foe', '鑰匙拿去。攤車我免費幫你換輪子。']] },
  { foe: 'ice', arena: 'fish', lv: 0.42, cut: 2, pay: 450, key: '北極製冰', pre: [['me', '你就是冰塊？'], ['foe', '……'], ['me', '話真少。'], ['foe', '手比較快。']], post: [['foe', '……不錯。'], ['foe', '房東有來找過我。開的價，很高。']] },
  { foe: 'scale', arena: 'fish', lv: 0.5, cut: 1, pay: 500, key: '秤仔菜攤', pre: [['foe', '你阿公走之前，還欠我三把蔥、兩斤薑。'], ['me', '多少，我付。'], ['foe', '不收錢。這種帳要用手算。']], post: [['foe', '夠了，扯平。蔥還是要還。'], ['foe', '你阿公當年也站在這裡，把上一個房東摔進魚箱。你不知道？']] },
  { foe: 'drum', arena: 'garage', lv: 0.58, cut: 1, pay: 600, key: '震天鼓館', pre: [['foe', '廟口的鼓我打了二十年。人比鼓好打，人會躲，比較有意思。'], ['me', '打完鼓聲會停嗎？'], ['foe', '看誰先停。']], post: [['foe', '你的拍子很穩。'], ['foe', '最後一把街上的鑰匙在阿鮪那裡。他只認力氣。']] },
  { foe: 'tuna', arena: 'fish', lv: 0.66, cut: 0, pay: 700, key: '順發魚行', pre: [['foe', '我一天搬四百箱魚。你幾公斤？'], ['me', '比魚重一點。'], ['foe', '那剛好，一手一個。']], post: [['foe', '哈，好久沒有躺著看天花板了。'], ['foe', '鑰匙拿去。頂樓那個人，八點就在等你。']] },
  { foe: 'ice', arena: 'roof', lv: 0.76, cut: 0, pay: 800, key: '電梯鑰匙', pre: [['me', '你怎麼在這裡？'], ['foe', '……他付了一年的冰錢。'], ['me', '所以你要擋我。'], ['foe', '我說好擋一次。一次就好。']], post: [['foe', '一次。擋完了。'], ['foe', '上去吧。小心他的左手，戴戒指。']] },
  { foe: 'landlord', arena: 'roof', lv: 0.86, cut: 0, pay: 3000, key: '總鑰匙', pre: [['foe', '合約明天到期。我給過你們整條街三十年，夠久了。'], ['me', '我阿公的攤子不在合約裡。'], ['foe', '所有東西都在合約裡。'], ['me', '那今天打烊以後，重寫。']], post: [['foe', '……三十年，沒有人敢踩髒我的西裝。'], ['me', '乾洗店在二樓，明天有開。'], ['foe', '總鑰匙給你。拆除公告，我自己去撕。']] },
];
export const ENDING = ['凌晨四點，老崙市場的鐵捲門一扇一扇拉起來。', '九把鑰匙掛回各自的攤位，總鑰匙掛在十七號攤的釘子上。', '沒有人說謝謝。塔塔送來一包鹽酥雞，沒有收錢。', '明天照常營業。'];
export const newSave = (custom) => ({ v: 1, custom, cash: 200, stat: { power: 4, speed: 4, tough: 4 }, own: { top: [0, 1, 2, 3], bottom: [0, 1, 2, 3], acc: [0] }, n: 0, done: false, tries: 0 });
export const statCost = (v) => 120 + (v - 4) * 90;
export const load = (k, d) => { try { return JSON.parse(localStorage.getItem('dayang.' + k)) ?? d; } catch { return d; } };
export const store = (k, v) => { try { localStorage.setItem('dayang.' + k, JSON.stringify(v)); } catch { /* private mode */ } };
