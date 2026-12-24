package tech.xvp.mixin;

import com.atsuishio.superbwarfare.entity.projectile.SwarmDroneEntity;
import org.objectweb.asm.Opcodes;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import tech.xvp.Guidance;

@Mixin(value = SwarmDroneEntity.class, remap = false)
public abstract class SwarmPathMixin {
    @Redirect(method = {"tick", "m_8119_"}, at = @At(value = "FIELD", opcode = Opcodes.GETFIELD,
            target = "Lcom/atsuishio/superbwarfare/entity/projectile/SwarmDroneEntity;randomFloat:F"))
    private float xvp$dronePath(SwarmDroneEntity drone) {
        return Guidance.steadyDrone(drone) ? 0 : drone.getRandomFloat();
    }
}
