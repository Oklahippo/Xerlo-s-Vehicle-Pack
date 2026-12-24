package tech.xvp.mixin;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.entity.vehicle.utils.VehicleMotionUtils;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import tech.xvp.OspreyCabin;

@Mixin(value = VehicleMotionUtils.class, remap = false)
public abstract class CabinPushMixin {
    @Inject(method = "handleEntityObbCollision", at = @At("HEAD"), cancellable = true)
    private void xvp$replaceHull(VehicleEntity vehicle, Entity entity, CallbackInfo callback) {
        if (entity instanceof Player && OspreyCabin.replacesHull(vehicle, entity)) callback.cancel();
    }
}
