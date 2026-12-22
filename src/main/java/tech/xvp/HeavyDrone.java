// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.client.animation.entity.BasicProjectileAnimationInstance;
import com.atsuishio.superbwarfare.init.ModItems;
import com.atsuishio.superbwarfare.init.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

final class HeavyDrone extends VerticalLaunch {
    private final BasicProjectileAnimationInstance<HeavyDrone> rotors;

    HeavyDrone(EntityType<? extends HeavyDrone> type, Level level) {
        super(type, level, 10, 0.65f);
        noCulling = true;
        rotors = level.isClientSide ? new BasicProjectileAnimationInstance<>(this, true) : null;
    }

    @Override
    public void shoot(double x, double y, double z, float velocity, float inaccuracy) {
        if (getOwner() != null) setYRot(getOwner().getRootVehicle().getYRot());
        super.shoot(x, y, z, velocity, inaccuracy);
    }

    @Override
    Vec3 approach(Vec3 offset) {
        return offset.add(0, Math.min(6, Math.max(0, offset.horizontalDistance() - 6)), 0);
    }

    @Override float pitch(double angle) { return 0; }
    @Override public float getMaxHealth() { return 4; }
    @Override public float getVolume() { return 0.6f; }
    @Override public Item getDefaultItem() { return ModItems.SWARM_DRONE.get(); }
    @Override public SoundEvent getSound() { return ModSounds.DRONE_ENGINE.get(); }
    @Override public BasicProjectileAnimationInstance<?> getAnimationInstance() { return rotors; }
}
