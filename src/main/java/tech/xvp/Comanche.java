// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import java.util.UUID;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3d;

/** Server-owned deployment and weapon interlocks for the Comanche. */
final class Comanche extends XvpVehicle {
    private static final EntityDataAccessor<Byte> TRAVEL =
            SynchedEntityData.defineId(Comanche.class, EntityDataSerializers.BYTE);
    private static final int DURATION = 32;
    private boolean deploying;
    private int previous;

    Comanche(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(TRAVEL, (byte) 0);
    }

    @Override
    public void tick() {
        previous = entityData.get(TRAVEL);
        super.tick();
        if (level().isClientSide) {
            return;
        }
        // Same terrain surface as SBW GPWS. Hysteresis avoids cycling over uneven ground.
        int ground = level().getHeight(Heightmap.Types.MOTION_BLOCKING, getBlockX(), getBlockZ());
        double clearance = getY() - ground;
        if (isWreck() || clearance <= 8) {
            deploying = false;
        } else if (clearance >= 12) {
            deploying = true;
        }
        int step = Mth.clamp(previous + (deploying ? 1 : -1), 0, DURATION);
        entityData.set(TRAVEL, (byte) step);
    }

    float deployment(float partialTick) {
        return Mth.lerp(partialTick, previous, entityData.get(TRAVEL)) / DURATION;
    }

    private boolean permitted(LivingEntity user, String key) {
        int seat = getSeatIndex(user);
        if (seat != 0 && seat != 1) {
            return false;
        }
        boolean ready = entityData.get(TRAVEL) == DURATION;
        return switch (key) {
            case "Rocket" -> seat == 0;
            case "Cannon" -> seat == 1 && ready;
            case "DriverMissile" -> ready;
            case "AirMissile" -> true;
            default -> false;
        };
    }

    private boolean selectedAllowed(LivingEntity user) {
        int seat = getSeatIndex(user);
        if (seat < 0 || seat > 1) {
            return false;
        }
        return switch (getWeaponIndex(seat)) {
            case 0 -> permitted(user, seat == 0 ? "Rocket" : "Cannon");
            case 1 -> permitted(user, "DriverMissile");
            case 2 -> permitted(user, "AirMissile");
            default -> false;
        };
    }

    @Override
    public boolean canShoot(LivingEntity user) {
        return selectedAllowed(user) && super.canShoot(user);
    }

    @Override
    public void vehicleShoot(LivingEntity user, UUID target, Vec3 position) {
        if (selectedAllowed(user)) {
            super.vehicleShoot(user, target, position);
        }
    }

    @Override
    public void vehicleShoot(LivingEntity user, String key, Vec3 position) {
        if (permitted(user, key)) {
            super.vehicleShoot(user, key, position);
        }
    }

    @Override
    public void vehicleShoot(LivingEntity user, String key, UUID target, Vec3 position) {
        if (permitted(user, key)) {
            super.vehicleShoot(user, key, target, position);
        }
    }

    @Override
    public Vec3 getZoomPos(Entity passenger, float partialTick) {
        if (getSeatIndex(passenger) == 1 && getWeaponIndex(1) == 0 && entityData.get(TRAVEL) == DURATION) {
            var sight = getBarrelTransform(partialTick).transformPosition(0, 0.12, 1.31, new Vector3d());
            return new Vec3(sight.x, sight.y, sight.z);
        }
        return getCameraPos(passenger, partialTick);
    }
}
