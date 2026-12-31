// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import java.util.UUID;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.api.distmarker.OnlyIn;
import org.joml.Vector3d;

final class M1E3 extends XvpVehicle {
    private int sight, previousSight;
    private int serviceLift, previousServiceLift;

    M1E3(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    public void tick() {
        super.tick();
        if (!level().isClientSide) return;
        previousSight = sight;
        previousServiceLift = serviceLift;
        boolean servicing = doorProgress(1) > 0 && !isWreck();
        boolean observing = getNthEntity(0) != null && !isWreck();
        sight = Mth.clamp(sight + (observing || servicing ? 1 : -1), 0, 12);
        serviceLift = Mth.clamp(serviceLift + (servicing && !isVehicle() && onGround() ? 1 : -1), 0, 25);
    }

    float sightProgress(float partial) {
        return Mth.lerp(partial, previousSight, sight) / 12f;
    }

    float liftProgress(float partial) {
        return Mth.lerp(partial, previousServiceLift, serviceLift) / 25f;
    }

    @Override
    boolean groundLockOnly() {
        return true;
    }

    @Override
    protected boolean ready(LivingEntity user, String key) {
        if (user == null || key == null || isWreck()) return false;
        int seat = getSeatIndex(user);
        if (seat < 0 || seat > 1 || !key.equals(getGunName(seat))) return false;
        return switch (key) {
            case "Cannon", "MachineGun" -> seat == 0;
            case "PassengerMachineGun", "Missile" -> seat == 1;
            default -> false;
        };
    }

    @Override
    public boolean canShoot(LivingEntity user) {
        int seat = user == null ? -1 : getSeatIndex(user);
        return seat >= 0 && seat < 2 && ready(user, getGunName(seat)) && super.canShoot(user);
    }

    @Override
    public void vehicleShoot(LivingEntity user, UUID lock, Vec3 target) {
        int seat = user == null ? -1 : getSeatIndex(user);
        if (seat >= 0 && seat < 2) super.vehicleShoot(user, getGunName(seat), lock, target);
    }

    @Override
    public Vec3 getZoomPos(Entity passenger, float partial) {
        int seat = getSeatIndex(passenger);
        if (seat == 1) {
            Vector3d eye = getGunTransform(partial).transformPosition(-.346, .454, .37, new Vector3d());
            return new Vec3(eye.x, eye.y, eye.z).add(getPassengerWeaponStationVector(partial).scale(.04));
        }
        if (seat == 2) {
            Vector3d eye = getTurretTransform(partial).transformPosition(.995, .951, 1.094, new Vector3d());
            return new Vec3(eye.x, eye.y, eye.z).add(passenger.getViewVector(partial).scale(.26));
        }
        return super.getZoomPos(passenger, partial);
    }

    @Override
    @OnlyIn(Dist.CLIENT)
    public Vec3 getCameraPosition(float partial, Player player, boolean zoom, boolean firstPerson) {
        if (firstPerson && getSeatIndex(player) == 2 && Client.panorama()) return getZoomPos(player, partial);
        return super.getCameraPosition(partial, player, zoom, firstPerson);
    }
}
