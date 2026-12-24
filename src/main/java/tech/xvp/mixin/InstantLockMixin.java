package tech.xvp.mixin;

import com.atsuishio.superbwarfare.event.ClientEventHandler;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import tech.xvp.Client;

@Mixin(value = ClientEventHandler.class, remap = false)
public abstract class InstantLockMixin {
    @Inject(method = "vehicleWeaponSeeking", at = @At("HEAD"), cancellable = true)
    private void xvp$waitForRelease(Player player, CallbackInfo callback) {
        if (Client.blockReacquisition()) callback.cancel();
    }

    @Inject(method = "vehicleWeaponSeeking", at = @At("RETURN"))
    private void xvp$instantLock(Player player, CallbackInfo callback) {
        Client.updateAim(player);
    }
}
