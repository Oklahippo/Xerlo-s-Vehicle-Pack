package tech.xvp.mixin;

import com.atsuishio.superbwarfare.data.gun.GunProp;
import com.atsuishio.superbwarfare.data.gun.SeekWeaponInfo;
import com.atsuishio.superbwarfare.event.ClientEventHandler;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import tech.xvp.Client;
import tech.xvp.XvpVehicle;

@Mixin(value = SeekWeaponInfo.class, remap = false)
public abstract class SeekModeMixin {
    @Unique
    private boolean xvp$pointTarget() {
        var client = Minecraft.getInstance();
        if (client == null || !client.isSameThread() || !Client.assistedSelected()
                || ClientEventHandler.seekingEntityVehicle != null
                || (ClientEventHandler.lockingPosVehicle == null && ClientEventHandler.nearestEntityVehicle != null)) {
            return false;
        }
        var player = client.player;
        if (player == null || !(player.getVehicle() instanceof XvpVehicle vehicle)) return false;
        var gun = vehicle.getGunData(player);
        return gun != null && gun.get(GunProp.SEEK_WEAPON_INFO) == (Object) this;
    }

    @Inject(method = "getOnlyLockBlock", at = @At("RETURN"), cancellable = true)
    private void xvp$groundPoint(CallbackInfoReturnable<Boolean> result) {
        if (xvp$pointTarget()) result.setReturnValue(true);
    }

    @Inject(method = "getOnlyLockEntity", at = @At("RETURN"), cancellable = true)
    private void xvp$entity(CallbackInfoReturnable<Boolean> result) {
        if (xvp$pointTarget()) result.setReturnValue(false);
    }
}
