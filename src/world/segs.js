// Ring edges shared by the rules and the scenery. nx,nz point outwards.
const seg = (id, side, at, w, type, prop) => { const [hx, hz] = seg.h, m = { N: [at, -hz, 0, -1], S: [at, hz, 0, 1], E: [hx, at, 1, 0], W: [-hx, at, -1, 0] }[side]; return { id, x: m[0], z: m[1], nx: m[2], nz: m[3], w, type, prop }; };
const make = (name, sub, hx, hz, bgm, list) => { seg.h = [hx, hz]; const S = list.map((l, i) => seg(i, ...l)); return { name, sub, hx, hz, bgm, segs: S }; };
export const ARENAS = {
  fish: make('漁市拍賣場', '凌晨兩點，冰還沒融', 4.6, 3.5, 'bgm_fish', [['N', -3.3, 2.6, 'break', 'crates'], ['N', -0.4, 3.2, 'wall', 'freezer'], ['N', 2.9, 3.4, 'crowd'], ['E', -1.9, 3.2, 'crowd'], ['E', 1.6, 3.8, 'wall', 'tank'], ['W', -1.75, 3.5, 'crowd'], ['W', 1.75, 3.5, 'break', 'crates'], ['S', 0, 9.2, 'crowd']]),
  garage: make('通達車業', '鐵門半拉，油還是熱的', 4.4, 3.4, 'bgm_garage', [['N', -3.2, 2.4, 'break', 'toolcart'], ['N', 0, 4.0, 'shutter', 'shutter'], ['N', 3.2, 2.4, 'crowd'], ['E', -1.7, 3.4, 'break', 'tyres'], ['E', 1.7, 3.4, 'crowd'], ['W', -1.7, 3.4, 'wall', 'lift'], ['W', 1.7, 3.4, 'crowd'], ['S', 0, 8.8, 'crowd']]),
  night: make('夜市尾巷', '收攤以後才熱鬧', 4.8, 3.4, 'bgm_night', [['N', -3.2, 3.2, 'shutter', 'shutter'], ['N', -0.3, 2.6, 'break', 'stall'], ['N', 2.9, 3.8, 'wall', 'claw'], ['E', -1.7, 3.4, 'crowd'], ['E', 1.7, 3.4, 'break', 'stools'], ['W', -1.7, 3.4, 'crowd'], ['W', 1.7, 3.4, 'crowd'], ['S', 0, 9.6, 'crowd']]),
  roof: make('停車塔頂樓', '租約到期日，下雨', 4.8, 3.6, 'bgm_roof', [['N', -3.0, 3.6, 'wall', 'car'], ['N', 0.4, 3.2, 'crowd'], ['N', 3.4, 2.8, 'break', 'planters'], ['E', -1.8, 3.6, 'wall', 'car2'], ['E', 1.8, 3.6, 'crowd'], ['W', -1.8, 3.6, 'crowd'], ['W', 1.8, 3.6, 'break', 'signs'], ['S', 0, 9.6, 'crowd']]),
};
