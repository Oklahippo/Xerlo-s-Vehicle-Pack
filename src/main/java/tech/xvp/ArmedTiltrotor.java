package tech.xvp;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

public abstract class ArmedTiltrotor extends Osprey {
    ArmedTiltrotor(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    public Vec3 getVectorFromString(String direction, float partial, int seatIndex) {
        if (seatIndex == 0 && "ClientCamera".equals(direction)) return getViewVector(partial);
        return super.getVectorFromString(direction, partial, seatIndex);
    }
}
