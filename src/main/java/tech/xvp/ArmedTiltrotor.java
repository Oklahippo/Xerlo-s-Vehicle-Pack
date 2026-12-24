package tech.xvp;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

public abstract class ArmedTiltrotor extends Osprey {
    private double lastHeat;
    private float angle, previousAngle, speed;

    ArmedTiltrotor(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    public Vec3 getVectorFromString(String direction, float partial, int seatIndex) {
        if (seatIndex == 0 && "ClientCamera".equals(direction)) return getViewVector(partial);
        return super.getVectorFromString(direction, partial, seatIndex);
    }

    @Override
    public void tick() {
        super.tick();
        if (!level().isClientSide) return;
        previousAngle = angle;
        var cannon = getGunData("Cannon");
        double heat = cannon == null ? 0 : cannon.heat.get();
        speed = heat > lastHeat ? 65 : Math.max(0, speed - 5);
        lastHeat = heat;
        angle += speed;
    }

    float barrelAngle(float partial) {
        return Mth.lerp(partial, previousAngle, angle);
    }
}
