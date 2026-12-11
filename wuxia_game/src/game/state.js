import { applyItem, randomName } from "../data/content.js";

export function createLife(gender, origin, item) {
  const stats = {
    gender,
    originId: origin.id,
    originName: origin.name,
    clan: origin.clan,
    grabId: item.id,
    grabName: item.name,
    grabHint: item.hint,
    name: randomName(gender),
    age: 1,
    bone: origin.bone,
    wit: origin.wit,
    luck: origin.luck,
    will: origin.will,
    virtue: origin.virtue,
    money: origin.money,
    maxHp: 100,
    hp: 100,
    sta: 100,
    maxSta: 100,
    injured: false,
    dead: false,
    flags: { parent: false, bully: false, play: 0 },
  };
  applyItem(stats, item);
  stats.maxHp = 90 + stats.bone * 4;
  stats.hp = stats.maxHp;
  stats.maxSta = 80 + stats.bone * 3 + stats.will * 2;
  stats.sta = stats.maxSta;
  return stats;
}

export function ageUp(life, months = 8) {
  life.age = Math.min(150, +(life.age + months / 12).toFixed(1));
}

export function injure(life, amount = 2) {
  life.injured = true;
  life.bone = Math.max(1, life.bone - amount);
  life.maxHp = 90 + life.bone * 4;
  life.hp = Math.min(life.hp, Math.floor(life.maxHp * 0.45));
}

export function kill(life) {
  life.dead = true;
  life.hp = 0;
}
