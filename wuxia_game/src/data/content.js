export const ORIGINS = [
  { id: "farmer", name: "农户", clan: "清河乡", hint: "泥里讨生活，身子先硬。", bone: 8, wit: 4, luck: 5, will: 6, virtue: 6, money: 8 },
  { id: "merchant", name: "商贾", clan: "临水陈记", hint: "账本比刀快，路也比刀宽。", bone: 4, wit: 7, luck: 8, will: 5, virtue: 5, money: 42 },
  { id: "official", name: "官宦", clan: "州衙柳府", hint: "门第在，规矩也在。", bone: 4, wit: 8, luck: 6, will: 5, virtue: 7, money: 28 },
  { id: "clan", name: "世家", clan: "云门沈氏", hint: "家学未传满，骨血先压人。", bone: 7, wit: 7, luck: 6, will: 6, virtue: 6, money: 36 },
  { id: "sect", name: "宗门", clan: "青岩观", hint: "外门一角，晨钟已入骨。", bone: 6, wit: 6, luck: 5, will: 8, virtue: 7, money: 16 },
  { id: "hidden", name: "隐世", clan: "无名谷", hint: "世上无籍，命里有缺口。", bone: 6, wit: 6, luck: 9, will: 7, virtue: 5, money: 12 },
];

export const ITEMS = [
  { id: "hoe", name: "锄头", origin: "farmer", tag: "farm", rare: "凡物", bone: 2, hint: "把式从土里长。" },
  { id: "basket", name: "竹篓", origin: "farmer", tag: "farm", rare: "凡物", will: 1, hint: "能背，才走得远。" },
  { id: "sickle", name: "镰刀", origin: "farmer", tag: "farm", rare: "凡物", bone: 1, will: 1, hint: "刃不长，也能割。" },
  { id: "grain", name: "稻穗", origin: "farmer", tag: "farm", rare: "凡物", virtue: 1, luck: 1, hint: "一饭恩，记一辈子。" },
  { id: "hat", name: "斗笠", origin: "farmer", tag: "farm", rare: "少见", will: 2, hint: "风雨里仍要出门。" },
  { id: "abacus", name: "算盘", origin: "merchant", tag: "money", rare: "凡物", wit: 2, hint: "心先会算。" },
  { id: "ingot", name: "银锭", origin: "merchant", tag: "money", rare: "少见", luck: 2, money: 20, hint: "手里有底气。" },
  { id: "ledger", name: "账本", origin: "merchant", tag: "money", rare: "凡物", wit: 1, will: 1, hint: "世上事，多记在纸上。" },
  { id: "scale", name: "金秤", origin: "merchant", tag: "money", rare: "凡物", wit: 1, luck: 1, hint: "轻重大小，自己有数。" },
  { id: "tea", name: "茶壶", origin: "merchant", tag: "money", rare: "少见", virtue: 1, wit: 1, hint: "席上先会说话。" },
  { id: "seal", name: "官印", origin: "official", tag: "office", rare: "罕物", wit: 2, virtue: 1, hint: "权柄是双刃。" },
  { id: "scroll", name: "文书", origin: "official", tag: "book", rare: "凡物", wit: 2, hint: "字写端正，路才正。" },
  { id: "brush", name: "笔墨", origin: "official", tag: "book", rare: "凡物", wit: 1, virtue: 1, hint: "文心先种下。" },
  { id: "ruler", name: "戒尺", origin: "official", tag: "office", rare: "凡物", will: 2, hint: "规矩比疼记得久。" },
  { id: "cap", name: "乌纱", origin: "official", tag: "office", rare: "少见", luck: 1, wit: 1, hint: "功名在远处招手。" },
  { id: "jade", name: "玉佩", origin: "clan", tag: "fate", rare: "少见", luck: 2, virtue: 1, hint: "祖上留的口气。" },
  { id: "bow", name: "良弓", origin: "clan", tag: "martial", rare: "凡物", bone: 2, hint: "世家也练手。" },
  { id: "gene", name: "族谱", origin: "clan", tag: "book", rare: "凡物", virtue: 2, hint: "姓名不是自己的。" },
  { id: "oldbook", name: "旧剑谱", origin: "clan", tag: "martial", rare: "罕物", bone: 1, wit: 1, hint: "缺页，却是真东西。" },
  { id: "ruyi", name: "玉如意", origin: "clan", tag: "fate", rare: "少见", luck: 2, hint: "人说此子贵。" },
  { id: "woodsword", name: "小木剑", origin: "sect", tag: "martial", rare: "凡物", bone: 1, will: 1, hint: "先有姿势。" },
  { id: "dust", name: "拂尘", origin: "sect", tag: "martial", rare: "少见", will: 2, hint: "心要静，手才稳。" },
  { id: "sutra", name: "道经", origin: "sect", tag: "book", rare: "凡物", wit: 1, will: 1, hint: "字能压邪念。" },
  { id: "pouch", name: "药囊", origin: "sect", tag: "fate", rare: "凡物", virtue: 1, luck: 1, hint: "能救人，也能自救。" },
  { id: "beads", name: "念珠", origin: "sect", tag: "book", rare: "少见", will: 2, hint: "数完一百八，气才顺。" },
  { id: "stone", name: "无名石", origin: "hidden", tag: "fate", rare: "机缘", luck: 3, hint: "握着发沉，不像凡物。" },
  { id: "shard", name: "玉片", origin: "hidden", tag: "fate", rare: "机缘", wit: 1, luck: 2, hint: "缺了一角，像把钥匙。" },
  { id: "token", name: "残经", origin: "hidden", tag: "martial", rare: "机缘", bone: 1, wit: 2, hint: "半卷字，够想一辈子。" },
  { id: "mirror", name: "古铜镜", origin: "hidden", tag: "fate", rare: "机缘", will: 1, luck: 2, hint: "照见的不是这张脸。" },
  { id: "flute", name: "玉笛", origin: "hidden", tag: "fate", rare: "罕物", wit: 2, luck: 1, hint: "音律里藏着另一路。" },
  { id: "coin", name: "破旧铜钱", origin: null, tag: "money", rare: "凡物", luck: 1, money: 6, hint: "穷家里也能抓到钱。" },
  { id: "book", name: "半旧书卷", origin: null, tag: "book", rare: "凡物", wit: 2, hint: "识字，路就宽一寸。" },
  { id: "knife", name: "柴刀", origin: null, tag: "martial", rare: "凡物", bone: 2, hint: "不是武功，是活路。" },
  { id: "cloth", name: "粗布衣", origin: null, tag: "farm", rare: "凡物", will: 1, virtue: 1, hint: "先活着。" },
];

const MALE = ["沈白", "柳川", "陈远", "张石", "顾衡", "陆青", "周野", "韩铮"];
const FEMALE = ["沈晚", "柳絮", "陈疏", "张禾", "顾清", "陆宁", "周棠", "韩霜"];

export function randomName(gender) {
  const pool = gender === "female" ? FEMALE : MALE;
  return pool[Math.floor(Math.random() * pool.length)];
}

export function pickOrigin() {
  const weights = { farmer: 28, merchant: 22, official: 16, clan: 14, sect: 12, hidden: 8 };
  const sum = Object.values(weights).reduce((a, b) => a + b, 0);
  let r = Math.random() * sum;
  for (const o of ORIGINS) {
    r -= weights[o.id];
    if (r <= 0) return o;
  }
  return ORIGINS[0];
}

export function pickGrabItems(originId, count = 10) {
  const mine = ITEMS.filter((i) => i.origin === originId);
  const other = ITEMS.filter((i) => i.origin !== originId);
  const associatedTarget = Math.max(5, Math.ceil(count * 0.5));
  const picked = [];
  const take = (pool, n) => {
    const copy = [...pool].sort(() => Math.random() - 0.5);
    for (const it of copy) {
      if (picked.length >= n) break;
      if (!picked.some((p) => p.id === it.id)) picked.push(it);
    }
  };
  take(mine, associatedTarget);
  take(other, count);
  while (picked.length < count) take(ITEMS, count);
  return picked.slice(0, count);
}

export function applyItem(stats, item) {
  for (const k of ["bone", "wit", "luck", "will", "virtue", "money"]) {
    if (item[k]) stats[k] += item[k];
  }
}

export function originById(id) {
  return ORIGINS.find((o) => o.id === id);
}
