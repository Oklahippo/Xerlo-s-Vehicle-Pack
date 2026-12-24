package tech.xvp;

import com.atsuishio.superbwarfare.entity.projectile.SwarmDroneEntity;
import com.atsuishio.superbwarfare.init.ModDamageTypes;
import com.atsuishio.superbwarfare.tools.DamageHandlerKt;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

final class HeavyDrone extends SwarmDroneEntity {
    HeavyDrone(EntityType<? extends HeavyDrone> type, Level level) {
        super(type, level);
    }

    @Override
    public void performDamage(Entity target, float damage, boolean headshot) {
        if (damage <= 0) return;
        var source = headshot
                ? ModDamageTypes.causeProjectileHitHeadshotDamage(level().registryAccess(), this, getOwner())
                : ModDamageTypes.causeProjectileHitDamage(level().registryAccess(), this, getOwner());
        DamageHandlerKt.forceHurt(target, source, damage * 1.25f * (headshot ? getHeadShot() : 1f));
        target.invulnerableTime = 0;
    }
}
