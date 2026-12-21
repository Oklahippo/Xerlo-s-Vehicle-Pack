// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.init.ModItems;
import com.atsuishio.superbwarfare.init.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

final class LoiteringMunition extends VerticalLaunch {
    LoiteringMunition(EntityType<? extends LoiteringMunition> type, Level level) {
        super(type, level, 8, 1.35f);
    }

    @Override
    Vec3 approach(Vec3 offset) {
        double distance = offset.horizontalDistance();
        Vec3 elevated = offset.add(0, Math.min(20, Math.max(0, distance - 10) * 1.5), 0);
        return new Vec3(elevated.x, elevated.y * Math.max(1, distance / 10), elevated.z);
    }

    @Override
    public void tick() {
        super.tick();
        if (isAlive()) mediumTrail();
    }

    @Override public Item getDefaultItem() { return ModItems.MEDIUM_ANTI_GROUND_MISSILE.get(); }
    @Override public SoundEvent getSound() { return ModSounds.ROCKET_FLY.get(); }
    @Override public float getVolume() { return 0.7f; }
}
