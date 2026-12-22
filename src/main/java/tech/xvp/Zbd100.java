// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;

/** The four operators share two physical magazines and one launch cover. */
final class Zbd100 extends XvpVehicle {
    private static final EntityDataAccessor<Byte> LID = counter();
    private static final EntityDataAccessor<Byte> LEFT = counter();
    private static final EntityDataAccessor<Byte> RIGHT = counter();
    private static final int LID_TICKS = 28;
    private static final int DEPLOY_TICKS = 109;
    private int lastLid, lastLeft, lastRight;
    private int lid, left, right;

    private static EntityDataAccessor<Byte> counter() {
        return SynchedEntityData.defineId(Zbd100.class, EntityDataSerializers.BYTE);
    }

    Zbd100(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(LID, (byte) 0);
        builder.define(LEFT, (byte) 0);
        builder.define(RIGHT, (byte) 0);
    }

    private boolean missileSelected() {
        for (int seat = 1; seat <= 4; seat++) {
            if (getNthEntity(seat) != null && "Missile".equals(getGunName(seat))) {
                return true;
            }
        }
        return false;
    }

    @Override
    public void tick() {
        super.tick();
        if (!level().isClientSide) {
            int count = isWreck() ? 0 : getAmmoCount("SwarmDrone");
            advance(LID, !isWreck() && missileSelected(), LID_TICKS);
            var gun = getGunData("SwarmDrone");
            int remaining = !isWreck() && gun != null && gun.reloading() ? gun.reload.time() - 1 : 0;
            int incoming = remaining > 0 && remaining <= DEPLOY_TICKS && count < 2
                    ? Math.min(2 - count, gun.countBackupAmmo(this)) : 0;
            updateLift(LEFT, 1, count, incoming, remaining);
            updateLift(RIGHT, 2, count, incoming, remaining);
        }
        lastLeft = left;
        lastRight = right;
        lastLid = lid;
        left = Math.abs(entityData.get(LEFT));
        right = Math.abs(entityData.get(RIGHT));
        if (tickCount == 1) {
            lastLeft = left;
            lastRight = right;
        }
        lid = entityData.get(LID);
    }

    private void updateLift(EntityDataAccessor<Byte> key, int slot, int loaded, int incoming, int remaining) {
        int pose;
        if (slot <= loaded) {
            pose = DEPLOY_TICKS;
        } else if (slot <= loaded + incoming) {
            pose = DEPLOY_TICKS - remaining;
        } else {
            pose = Math.min(0, 4 - Math.abs(entityData.get(key)));
        }
        entityData.set(key, (byte) pose);
    }

    boolean droneVisible(boolean rightSide) {
        return !isWreck() && (getAmmoCount("SwarmDrone") >= (rightSide ? 2 : 1)
                || entityData.get(rightSide ? RIGHT : LEFT) > 0);
    }

    private void advance(EntityDataAccessor<Byte> key, boolean opening, int end) {
        int next = entityData.get(key) + (opening ? 1 : -1);
        entityData.set(key, (byte) Mth.clamp(next, 0, end));
    }

    float travel(String action, String bone, float partialTick) {
        if (action.equals("vls_open")) {
            return Mth.lerp(partialTick, lastLid, lid);
        }
        return bone.contains("_L") ? Mth.lerp(partialTick, lastLeft, left)
                : Mth.lerp(partialTick, lastRight, right);
    }

    @Override
    protected boolean ready(LivingEntity user, String key) {
        if (user == null || key == null) return false;
        int seat = getSeatIndex(user);
        if (seat < 0 || seat > 4 || !key.equals(getGunName(seat))) return false;
        if (seat == 0) return key.equals("Cannon") || key.equals("MachineGun");
        return switch (key) {
            case "Missile" -> entityData.get(LID) == LID_TICKS;
            case "SwarmDrone" -> getAmmoCount(key) > 0;
            default -> false;
        };
    }

    @Override
    public boolean canShoot(LivingEntity user) {
        return user != null && ready(user, getGunName(getSeatIndex(user))) && super.canShoot(user);
    }
}
