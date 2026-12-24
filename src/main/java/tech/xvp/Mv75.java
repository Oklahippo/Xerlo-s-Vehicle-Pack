package tech.xvp;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3d;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;

/** MV-75A crew assignments and local barrel animation on the shared tiltrotor controller. */
final class Mv75 extends ArmedTiltrotor {

    Mv75(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    public Vec3 getZoomPos(Entity passenger, float partial) {
        if (getSeatIndex(passenger) == 1 && "Cannon".equals(getGunName(1))) {
            var sight = getBarrelTransform(partial).transformPosition(0, 0.09, 1.48, new Vector3d());
            return new Vec3(sight.x, sight.y, sight.z);
        }
        return super.getZoomPos(passenger, partial);
    }

    private Vec3 launcherDirection(float partial) {
        var port = getGunData("SwarmDrone").firePosition();
        var local = Math.abs(port.x) > 1.5 ? new Vector3d(0, 0, -1) : new Vector3d(Math.signum(port.x), 0, 0);
        var world = getVehicleTransform(partial).transformDirection(local).normalize();
        return new Vec3(world.x, world.y, world.z);
    }

    @Override
    public Vec3 getShootVec(Entity passenger, float partial) {
        if (passenger != null && passenger.getVehicle() == this
                && "SwarmDrone".equals(getGunName(getSeatIndex(passenger)))) return launcherDirection(partial);
        return super.getShootVec(passenger, partial);
    }

    @Override
    public Vec3 getShootVec(String key, float partial) {
        return "SwarmDrone".equals(key) ? launcherDirection(partial) : super.getShootVec(key, partial);
    }

    @Override
    protected boolean ready(LivingEntity user, String key) {
        if (user == null || key == null || isWreck()) return false;
        int seat = getSeatIndex(user);
        if (seat < 0 || !key.equals(getGunName(seat))) return false;
        return switch (key) {
            case "Cannon" -> seat == 1;
            case "NSM", "RedWolf" -> seat < 2;
            case "SwarmDrone" -> seat == 2 || seat == 3;
            default -> false;
        };
    }
}
