import { _decorator, Component, director, find } from 'cc';
import { KeyboardMovement } from './KeyboardMovement';

const { ccclass } = _decorator;

/** 挂在任意常驻节点（如 Main Camera），启动时给士兵挂上键盘移动（避免预制体里手写脚本引用失效）。 */
@ccclass('GameEntry')
export class GameEntry extends Component {
    onLoad() {
        const scene = director.getScene();
        if (!scene) {
            return;
        }
        const soldier =
            scene.getChildByName('soldier') ??
            find('soldier', scene) ??
            find('/soldier');
        if (soldier && !soldier.getComponent(KeyboardMovement)) {
            soldier.addComponent(KeyboardMovement);
        }
    }
}
