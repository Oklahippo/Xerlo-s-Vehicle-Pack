package tech.xvp.mixin;

import java.util.List;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import tech.xvp.OspreyCabin;

@Mixin(Entity.class)
public abstract class CabinCollisionMixin {
    @ModifyVariable(method = {"collideBoundingBox", "m_198894_"}, at = @At("HEAD"), argsOnly = true,
            ordinal = 0, remap = false)
    private static List<VoxelShape> xvp$cabin(List<VoxelShape> original, Entity entity, Vec3 motion,
                                               AABB bounds, Level level, List<VoxelShape> shapes) {
        if (entity instanceof Player player && !player.isPassenger() && !player.isSpectator() && !player.noPhysics) {
            return OspreyCabin.collisions(player, bounds.expandTowards(motion), original);
        }
        return original;
    }
}
