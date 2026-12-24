package tech.xvp.mixin;

import com.atsuishio.superbwarfare.event.ClientEventHandler;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import tech.xvp.ArmedTiltrotor;

@Mixin(value = ClientEventHandler.class, remap = false)
public abstract class PilotCameraMixin {
    @Inject(method = "isNacelleCam", at = @At("HEAD"), cancellable = true)
    private static void xvp$pilotZoom(Player player, CallbackInfoReturnable<Boolean> result) {
        if (player.getVehicle() instanceof ArmedTiltrotor aircraft && aircraft.getSeatIndex(player) == 0) {
            result.setReturnValue(false);
        }
    }
}
