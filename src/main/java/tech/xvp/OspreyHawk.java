package tech.xvp;

import com.atsuishio.superbwarfare.tools.SeekTool;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;

final class OspreyHawk extends ArmedTiltrotor {
    OspreyHawk(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    boolean requiresGuidedLock(String key) {
        return "AirMissile".equals(key);
    }

    @Override
    boolean validLock(String key, Entity target) {
        return guidedTarget(target) && (!"AirMissile".equals(key)
                || SeekTool.IN_HEIGHT_RANGE.test(target.getRootVehicle(), 3.0, Double.MAX_VALUE));
    }

    @Override
    protected boolean ready(LivingEntity user, String key) {
        if (user == null || key == null || isWreck()) return false;
        int seat = getSeatIndex(user);
        if (seat < 0 || !key.equals(getGunName(seat))) return false;
        if (seat == 2) return "PassengerMachineGun".equals(key) && super.ready(user, key);
        if (seat > 2) return false;
        return switch (key) {
            case "Cannon" -> seat == 1;
            case "Rocket" -> seat == 0;
            case "DriverMissile", "AirMissile" -> true;
            default -> false;
        };
    }
}
