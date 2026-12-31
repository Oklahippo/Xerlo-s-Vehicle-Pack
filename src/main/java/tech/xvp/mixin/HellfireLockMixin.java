package tech.xvp.mixin;

import com.atsuishio.superbwarfare.client.overlay.VehicleMainWeaponHudOverlay;
import com.atsuishio.superbwarfare.data.gun.SeekWeaponInfo;
import com.atsuishio.superbwarfare.event.ClientEventHandler;
import com.atsuishio.superbwarfare.tools.SeekTool;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import tech.xvp.Client;

@Mixin(value = {ClientEventHandler.class, VehicleMainWeaponHudOverlay.class}, remap = false)
public abstract class HellfireLockMixin {
    @Redirect(method = {"vehicleWeaponSeeking", "onVehicleMainWeaponHudOverlayClientTick"},
            at = @At(value = "INVOKE", target = "Lcom/atsuishio/superbwarfare/data/gun/SeekWeaponInfo;getSeekAngle()D"))
    private double xvp$trackingAngle(SeekWeaponInfo info) {
        return Client.trackingAim() ? 45.0 : info.getSeekAngle();
    }

    @Redirect(method = {"vehicleWeaponSeeking", "onVehicleMainWeaponHudOverlayClientTick"},
            at = @At(value = "INVOKE", target = "Lcom/atsuishio/superbwarfare/tools/SeekTool$Builder;heightRange(DD)Lcom/atsuishio/superbwarfare/tools/SeekTool$Builder;"))
    private SeekTool.Builder xvp$targets(SeekTool.Builder builder, double minimum, double maximum) {
        return Client.assistedSelected() ? builder.custom(Client::aimCandidate) : builder.heightRange(minimum, maximum);
    }
}
