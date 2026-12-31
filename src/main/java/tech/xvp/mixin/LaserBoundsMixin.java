package tech.xvp.mixin;

import com.atsuishio.superbwarfare.data.gun.ShootParameters;
import com.atsuishio.superbwarfare.item.gun.GunItem;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import tech.xvp.Ly1;

@Mixin(value = GunItem.class, remap = false)
public abstract class LaserBoundsMixin {
    @ModifyVariable(method = "shootRay", at = @At("STORE"), ordinal = 0)
    private AABB xvp$emitterBounds(AABB bounds, ShootParameters shot) {
        if (shot.ammoSupplier instanceof Ly1 truck && shot.shooter != null && shot.shooter == truck.getNthEntity(0)) {
            return bounds.move(shot.shootPosition.subtract(shot.shooter.getBoundingBox().getCenter()));
        }
        return bounds;
    }
}
