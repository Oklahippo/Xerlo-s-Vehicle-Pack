package tech.xvp.mixin;

import com.atsuishio.superbwarfare.entity.projectile.WireGuideMissileEntity;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import tech.xvp.Guidance;

@Mixin(value = WireGuideMissileEntity.class, remap = false)
public abstract class WireAimMixin {
    @ModifyArg(method = {"tick", "m_8119_"}, index = 0, at = @At(value = "INVOKE",
            target = "Lcom/atsuishio/superbwarfare/entity/projectile/WireGuideMissileEntity;turn(Lnet/minecraft/world/phys/Vec3;F)V"))
    private Vec3 xvp$aim(Vec3 manual) {
        return Guidance.aim((WireGuideMissileEntity) (Object) this, manual);
    }
}
