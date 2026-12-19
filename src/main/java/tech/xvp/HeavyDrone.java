// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.client.animation.entity.BasicProjectileAnimationInstance;
import com.atsuishio.superbwarfare.entity.projectile.Agm65Entity;
import com.atsuishio.superbwarfare.init.ModItems;
import com.atsuishio.superbwarfare.init.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;

final class HeavyDrone extends LoiteringMunition {
    private final BasicProjectileAnimationInstance<HeavyDrone> rotors;

    HeavyDrone(EntityType<? extends HeavyDrone> type, Level level) {
        super((EntityType<? extends Agm65Entity>) type, level, 0.65);
        rotors = level.isClientSide ? new BasicProjectileAnimationInstance<>(this, true) : null;
    }

    @Override public Item getDefaultItem() { return ModItems.SWARM_DRONE.get(); }
    @Override public SoundEvent getSound() { return ModSounds.DRONE_ENGINE.get(); }
    @Override public BasicProjectileAnimationInstance<?> getAnimationInstance() { return rotors; }
}
