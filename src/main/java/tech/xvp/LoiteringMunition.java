package tech.xvp;

import com.atsuishio.superbwarfare.entity.projectile.JavelinMissileEntity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

final class LoiteringMunition extends JavelinMissileEntity {
    LoiteringMunition(EntityType<? extends LoiteringMunition> type, Level level) {
        super(type, level);
        setAttackMode(true);
    }

    @Override
    public void shoot(double lateral, double vertical, double forward, float velocity, float spread) {
        super.shoot(0, 1, 0, velocity, 0);
    }
}
