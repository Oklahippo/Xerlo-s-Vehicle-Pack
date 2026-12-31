package tech.xvp.mixin;

import com.atsuishio.superbwarfare.data.gun.ShootParameters;
import com.atsuishio.superbwarfare.item.gun.GunItem;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import tech.xvp.Object787;
import tech.xvp.XvpVehicle;

@Mixin(value = GunItem.class, remap = false)
public abstract class TwinCannonMixin {
    @Redirect(method = "shoot(Lcom/atsuishio/superbwarfare/data/gun/ShootParameters;)V",
            at = @At(value = "INVOKE", target = "Lcom/atsuishio/superbwarfare/item/gun/GunItem;shootBullet(Lcom/atsuishio/superbwarfare/data/gun/ShootParameters;)Z"))
    private boolean xvp$fireAlternating(GunItem item, ShootParameters shot) {
        if (shot.ammoSupplier instanceof Object787 vehicle && shot.data == vehicle.getGunData("Cannon")) {
            return vehicle.fireAlternating(item, shot);
        }
        boolean fired = item.shootBullet(shot);
        if (fired && shot.ammoSupplier instanceof XvpVehicle vehicle) {
            vehicle.onRoundFired(shot);
        }
        return fired;
    }
}
