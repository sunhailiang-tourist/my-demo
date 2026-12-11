import {
    _decorator,
    Component,
    Vec3,
    input,
    Input,
    EventKeyboard,
    KeyCode,
} from 'cc';

const { ccclass, property } = _decorator;

@ccclass('KeyboardMovement')
export class KeyboardMovement extends Component {
    @property
    moveSpeed = 6;

    private readonly _dir = new Vec3();
    private readonly _target = new Vec3();
    private readonly _worldUp = new Vec3(0, 1, 0);
    private readonly _pressed = new Set<number>();

    onEnable() {
        input.on(Input.EventType.KEY_DOWN, this._down, this);
        input.on(Input.EventType.KEY_UP, this._up, this);
    }

    onDisable() {
        input.off(Input.EventType.KEY_DOWN, this._down, this);
        input.off(Input.EventType.KEY_UP, this._up, this);
    }

    private _down(e: EventKeyboard) {
        this._pressed.add(e.keyCode);
    }

    private _up(e: EventKeyboard) {
        this._pressed.delete(e.keyCode);
    }

    update(dt: number) {
        const k = this._pressed;
        const ax =
            (k.has(KeyCode.ARROW_RIGHT) ? 1 : 0) -
            (k.has(KeyCode.ARROW_LEFT) ? 1 : 0);
        const az =
            (k.has(KeyCode.ARROW_DOWN) ? 1 : 0) -
            (k.has(KeyCode.ARROW_UP) ? 1 : 0);
        if (ax === 0 && az === 0) {
            return;
        }

        Vec3.set(this._dir, ax, 0, az);
        this._dir.normalize();

        const step = this.moveSpeed * dt;
        const pos = this.node.worldPosition;
        this.node.setWorldPosition(
            pos.x + this._dir.x * step,
            pos.y,
            pos.z + this._dir.z * step
        );

        Vec3.set(
            this._target,
            pos.x + this._dir.x,
            pos.y,
            pos.z + this._dir.z
        );
        this.node.lookAt(this._target, this._worldUp);
    }
}
