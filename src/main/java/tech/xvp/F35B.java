package tech.xvp;

import com.atsuishio.superbwarfare.init.ModItems;
import com.atsuishio.superbwarfare.tools.SeekTool;
import java.util.UUID;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.item.ItemStack;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

final class F35B extends ArmedTiltrotor {
    private static final int BAY_TICKS = 28;
    private static final EntityDataAccessor<Byte> BAY =
            SynchedEntityData.defineId(F35B.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Integer> CONFIRMED_MARK =
            SynchedEntityData.defineId(F35B.class, EntityDataSerializers.INT);
    private int previousBay, bay;
    private int previousLift, lift;
    private float previousRoll, wheelRoll;
    private float previousFan, fan;
    private Designation designation;
    private int spareBombs;

    private record Designation(UUID pilot, String weapon, GuidedBomb.Target target, int mark, int refreshed) {}

    private static int markId(Guidance.Aim aim) {
        return aim.target() > 0 ? aim.target() : aim.point().hashCode() | Integer.MIN_VALUE;
    }

    boolean confirmed(Guidance.Aim aim) {
        return aim.vehicle() == getId() && entityData.get(CONFIRMED_MARK) == markId(aim);
    }

    boolean bombSelected() {
        String key = getGunName(0);
        return "Bomb".equals(key) || "SDB2".equals(key);
    }

    void designate(ServerPlayer player, Guidance.Aim aim) {
        if (player != getNthEntity(0)) return;
        var previous = designation;
        designation = null;
        if (!bombSelected() || aim.target() < 0 || isWreck()) return;
        var level = player.serverLevel();
        Entity target = aim.target() == 0 ? null : level.getEntity(aim.target());
        String weapon = getGunName(0);
        if (aim.target() != 0 && (!"SDB2".equals(weapon) || !GuidedBomb.groundVehicle(target))) return;
        Vec3 point = target == null ? aim.point() : target.getBoundingBox().getCenter();
        if (!(distanceToSqr(point) <= GuidedBomb.RANGE_SQR) || !level.hasChunkAt(BlockPos.containing(point))) return;
        if (target == null && previous != null && previous.target.vehicle() == null
                && previous.pilot.equals(player.getUUID()) && previous.weapon.equals(weapon)
                && tickCount - previous.refreshed <= 10 && point.distanceToSqr(previous.target.point()) < .0001) {
            designation = new Designation(previous.pilot, weapon, previous.target, previous.mark, tickCount);
            return;
        }
        Vec3 origin = getViewPos(player, 1);
        if (origin == null) return;
        Vec3 end = point.add(origin.vectorTo(point).normalize().scale(.15));
        var hit = level.clip(new ClipContext(origin, end, ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, player));
        if (hit.getType() == HitResult.Type.MISS ? target == null : hit.getLocation().distanceToSqr(point) > 1) return;
        var selected = new GuidedBomb.Target(target == null ? null : target.getUUID(),
                target == null ? hit.getLocation() : point);
        designation = new Designation(player.getUUID(), weapon, selected, markId(aim), tickCount);
    }

    GuidedBomb.Target releaseTarget(Entity pilot, boolean small) {
        if (pilot == null || pilot != getNthEntity(0) || designation == null || !designation.pilot.equals(pilot.getUUID())
                || !designation.weapon.equals(small ? "SDB2" : "Bomb") || tickCount - designation.refreshed > 10
                || !designation.weapon.equals(getGunName(0))) return null;
        return designation.target;
    }

    F35B(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(BAY, (byte) 0);
        builder.define(CONFIRMED_MARK, 0);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        spareBombs = Mth.clamp(tag.getInt("XvpBombReserve"), 0, 2);
        if (level().isClientSide || tag.getCompound("WeaponState").contains("SDB2")) return;
        int loaded = getAmmoCount("Bomb");
        if (loaded == 5 || loaded == 6) {
            spareBombs = loaded - 4;
            modifyGunData("Bomb", data -> {
                data.ammo.set(4);
                data.nbtVersion.invalidateState();
            });
        }
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (spareBombs > 0) tag.putInt("XvpBombReserve", spareBombs);
    }

    private void returnSpareBombs() {
        var inventory = getInventory();
        int slots = Math.min(getContainerSize(), inventory.getSlots());
        for (int slot = 0; slot < slots && spareBombs > 0; slot++) {
            while (spareBombs > 0 && inventory.insertItem(slot,
                    new ItemStack(ModItems.MEDIUM_AERIAL_BOMB.get()), false).isEmpty()) {
                spareBombs--;
            }
        }
    }

    @Override
    public void tick() {
        super.tick();
        previousBay = bay;
        if (!level().isClientSide) {
            if (spareBombs > 0 && (tickCount == 1 || tickCount % 20 == 0)) returnSpareBombs();
            var pilot = getNthEntity(0);
            String key = pilot == null ? null : getGunName(0);
            if (designation != null && (pilot == null || isWreck() || !designation.weapon.equals(key)
                    || tickCount - designation.refreshed > 10 || !designation.pilot.equals(pilot.getUUID()))) {
                designation = null;
            }
            entityData.set(CONFIRMED_MARK, designation == null ? 0 : designation.mark);
            boolean internal = "RadarMissile".equals(key) || "Bomb".equals(key) && getAmmoCount(key) <= 4;
            boolean open = internal && !isWreck() && getAmmoCount(key) > 0;
            entityData.set(BAY, (byte) Mth.clamp(bay + (open ? 1 : -1), 0, BAY_TICKS));
        }
        bay = entityData.get(BAY);
        if (!level().isClientSide) return;
        previousLift = lift;
        boolean active = !isWreck() && (getEngineStart() || !onGround());
        lift = Mth.clamp(lift + (active ? 1 : -1), 0, 72);
        previousFan = fan;
        fan += 53 * liftProgress(1) * Mth.clamp(getPower() / .1f, 0, 1);
        previousRoll = wheelRoll;
        if (onGround()) wheelRoll -= (float) getDeltaMovement().dot(getViewVector(1)) * 16;
    }

    float bayProgress(float partial) {
        return Mth.lerp(partial, previousBay, bay) / BAY_TICKS;
    }

    float liftProgress(float partial) {
        return Math.min(1 - blend(partial), Mth.lerp(partial, previousLift, lift) / 72f);
    }

    float wheelTravel(float partial) {
        return Mth.lerp(partial, previousRoll, wheelRoll);
    }

    float fanAngle(float partial) {
        return Mth.lerp(partial, previousFan, fan);
    }

    @Override
    boolean requiresGuidedLock(String key) {
        return "AirMissile".equals(key) || "RadarMissile".equals(key);
    }

    @Override
    boolean validLock(String key, Entity target) {
        return guidedTarget(target) && SeekTool.IN_HEIGHT_RANGE.test(target.getRootVehicle(), 3.0, Double.MAX_VALUE);
    }

    @Override
    protected boolean ready(LivingEntity user, String key) {
        if (user == null || user != getNthEntity(0) || key == null || !key.equals(getGunName(0)) || isWreck()) {
            return false;
        }
        return switch (key) {
            case "Cannon", "AirMissile", "SDB2" -> true;
            case "Bomb" -> getAmmoCount(key) > 2 || bay == BAY_TICKS;
            case "RadarMissile" -> bay == BAY_TICKS;
            default -> false;
        };
    }

    @Override
    public void vehicleShoot(LivingEntity user, UUID lock, Vec3 position) {
        if (user != null && user == getNthEntity(0)) {
            super.vehicleShoot(user, getGunName(0), lock, position);
        }
    }

    @Override
    public boolean canShoot(LivingEntity user) {
        return ready(user, getGunName(0)) && super.canShoot(user);
    }
}
