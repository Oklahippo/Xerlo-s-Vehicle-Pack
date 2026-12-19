// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.entity.projectile.Agm65Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

/** AGM-65 guidance with a vertical launch clearance phase and reduced cruise speed. */
class LoiteringMunition extends Agm65Entity {
    private static final int CLEARANCE_TICKS = 8;
    private final double cruiseSpeed;

    LoiteringMunition(EntityType<? extends Agm65Entity> type, Level level) {
        this(type, level, 1.35);
    }

    protected LoiteringMunition(EntityType<? extends Agm65Entity> type, Level level, double cruiseSpeed) {
        super(type, level);
        this.cruiseSpeed = cruiseSpeed;
    }

    @Override
    public void shoot(double x, double y, double z, float velocity, float inaccuracy) {
        super.shoot(0, 1, 0, velocity, 0);
    }

    @Override
    public void tick() {
        super.tick();
        if (tickCount <= CLEARANCE_TICKS) {
            setDeltaMovement(0, 1, 0);
        } else {
            setDeltaMovement(getLookAngle().scale(cruiseSpeed));
        }
    }

    @Override
    public float getCustomGravity() {
        return tickCount <= CLEARANCE_TICKS ? 0 : super.getCustomGravity();
    }
}
