// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.block.entity.ChargingStationBlockEntity;
import com.atsuishio.superbwarfare.block.entity.CreativeChargingStationBlockEntity;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.AABB;

/** Charging-station doors shared by XVP chassis and the SBW prism-based truck. */
final class ServiceDoors {
    private static final int DOOR_TICKS = 30;
    private static final int SCAN_INTERVAL = 5;
    private static final int MISSES_TO_CLOSE = 2;
    private static final double MAX_PARKED_SPEED_SQUARED = 0.0025;

    private float doorTicks;
    private float previousDoorTicks;
    private int missedScans;

    private final VehicleEntity owner;
    private final EntityDataAccessor<Boolean> servicing;

    ServiceDoors(VehicleEntity owner, EntityDataAccessor<Boolean> servicing) {
        this.owner = owner;
        this.servicing = servicing;
    }

    void tick() {
        if (!owner.level().isClientSide) {
            updateServicing();
        }
        // Sync only the target. Reversing mid-animation continues from the current angle.
        previousDoorTicks = doorTicks;
        int direction = owner.getEntityData().get(servicing) ? 1 : -1;
        doorTicks = Mth.clamp(doorTicks + direction, 0, DOOR_TICKS);
    }

    /** Returns the eased door travel from closed (0) to fully open (1). */
    float doorProgress(float partialTick) {
        float t = Mth.lerp(partialTick, previousDoorTicks, doorTicks) / DOOR_TICKS;
        return t * t * (3 - 2 * t);
    }

    private void updateServicing() {
        if (owner.isWreck() || owner.getDeltaMovement().lengthSqr() > MAX_PARKED_SPEED_SQUARED) {
            owner.getEntityData().set(servicing, false);
            return;
        }
        // Stagger vehicles across ticks and tolerate one missed scan at a station boundary.
        if ((owner.tickCount + owner.getId()) % SCAN_INTERVAL != 0) {
            return;
        }
        if (inStationRange() || (owner instanceof XvpVehicle vehicle && vehicle.holdDoors())) {
            missedScans = 0;
            owner.getEntityData().set(servicing, true);
        } else if (missedScans < MISSES_TO_CLOSE && ++missedScans == MISSES_TO_CLOSE) {
            owner.getEntityData().set(servicing, false);
        }
    }

    /** Match SBW station bounds even at full charge, without forcing chunks to load. */
    private boolean inStationRange() {
        int normal = ChargingStationBlockEntity.CHARGE_RADIUS;
        int creative = CreativeChargingStationBlockEntity.CHARGE_RADIUS;
        AABB vehicle = owner.getBoundingBox();
        AABB bounds = vehicle.inflate(Math.max(normal, creative) + 1);
        for (int x = Mth.floor(bounds.minX) >> 4; x <= (Mth.floor(bounds.maxX) >> 4); x++) {
            for (int z = Mth.floor(bounds.minZ) >> 4; z <= (Mth.floor(bounds.maxZ) >> 4); z++) {
                var chunk = owner.level().getChunkSource().getChunkNow(x, z);
                if (chunk == null) {
                    continue;
                }
                for (var block : chunk.getBlockEntities().values()) {
                    int radius = block instanceof CreativeChargingStationBlockEntity ? creative
                            : block instanceof ChargingStationBlockEntity ? normal : -1;
                    if (radius >= 0 && !block.isRemoved()
                            && new AABB(block.getBlockPos()).inflate(radius).intersects(vehicle)) {
                        return true;
                    }
                }
            }
        }
        return false;
    }
}
