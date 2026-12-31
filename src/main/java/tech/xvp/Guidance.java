package tech.xvp;

import com.atsuishio.superbwarfare.entity.projectile.JavelinMissileEntity;
import com.atsuishio.superbwarfare.entity.projectile.WireGuideMissileEntity;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

@EventBusSubscriber(modid = XvpMod.ID)
public final class Guidance {
    record Aim(int vehicle, int target, Vec3 point) implements CustomPacketPayload {
        static final Type<Aim> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath(XvpMod.ID, "aim"));
        @Override public Type<Aim> type() { return TYPE; }
    }
    private record Lock(Entity target, Vec3 point, long expires, UUID session, int seat) {}
    private final Map<UUID, Lock> locks = new HashMap<>();
    private WireGuideMissileEntity active;
    private long reservedAt = Long.MIN_VALUE;

    boolean reserve(XvpVehicle vehicle) {
        if (vehicle.getType() != XvpMod.MI_35M.get()) return true;
        long now = vehicle.level().getGameTime();
        if (now == reservedAt) return false;
        reservedAt = now;
        return true;
    }

    public static boolean steadyDrone(Entity drone) {
        return drone instanceof HeavyDrone;
    }

    static void register(PayloadRegistrar registrar) {
        registrar.playToServer(Aim.TYPE, StreamCodec.of(
                (buffer, aim) -> buffer.writeVarInt(aim.vehicle()).writeVarInt(aim.target())
                        .writeDouble(aim.point().x).writeDouble(aim.point().y).writeDouble(aim.point().z),
                buffer -> new Aim(buffer.readVarInt(), buffer.readVarInt(),
                        new Vec3(buffer.readDouble(), buffer.readDouble(), buffer.readDouble()))),
                (aim, context) -> {
                    ServerPlayer player = (ServerPlayer) context.player();
                    if (player.getVehicle() instanceof XvpVehicle vehicle
                            && vehicle.getId() == aim.vehicle()) vehicle.guidance.update(vehicle, player, aim);
                });
    }

    private void update(XvpVehicle vehicle, ServerPlayer player, Aim aim) {
        int seat = vehicle.getSeatIndex(player);
        if (vehicle instanceof F35B jet) {
            jet.designate(player, aim);
            return;
        }
        var previous = locks.remove(player.getUUID());
        if (aim.target() < 0 || seat < 0 || !vehicle.assisted(vehicle.getGunName(seat))) return;
        var level = player.serverLevel();
        var target = aim.target() == 0 ? null : level.getEntity(aim.target());
        if (aim.target() != 0 && !vehicle.assistedTarget(target)) return;
        Vec3 point = target == null ? aim.point() : target.getBoundingBox().getCenter();
        if (!(vehicle.distanceToSqr(point) <= 264 * 264) || !level.hasChunkAt(BlockPos.containing(point))) return;
        var hit = level.clip(new ClipContext(player.getEyePosition(), point.add(point.subtract(player.getEyePosition())
                .normalize().scale(0.2)), ClipContext.Block.VISUAL, ClipContext.Fluid.ANY, player));
        if (hit.getType() == HitResult.Type.MISS ? target == null : hit.getLocation().distanceToSqr(point) > 1) return;
        long now = level.getGameTime();
        boolean same = previous != null && previous.expires() >= now && previous.seat() == seat
                && previous.target() == target && (target != null || previous.point().distanceToSqr(point) < 0.01);
        locks.put(player.getUUID(), new Lock(target, point, now + 12,
                same ? previous.session() : UUID.randomUUID(), seat));
    }

    void tick(XvpVehicle vehicle) {
        locks.entrySet().removeIf(entry -> {
            var lock = entry.getValue();
            var occupant = vehicle.getNthEntity(lock.seat());
            return vehicle.level().getGameTime() > lock.expires() || occupant == null
                    || !occupant.getUUID().equals(entry.getKey()) || !vehicle.assisted(vehicle.getGunName(lock.seat()))
                    || lock.target() != null && !vehicle.assistedTarget(lock.target());
        });
        if (active != null && !active.isAlive()) {
            active = null;
            vehicle.setWireBusy(false);
        }
    }

    boolean busy(XvpVehicle vehicle, String key) {
        return vehicle.getType() == XvpMod.MI_35M.get() && vehicle.assisted(key)
                && (vehicle.level().isClientSide ? vehicle.wireBusy() : active != null && active.isAlive());
    }

    @SubscribeEvent
    public static void launched(EntityJoinLevelEvent event) {
        if (event.getLevel().isClientSide || event.loadedFromDisk()) return;
        if (event.getEntity() instanceof JavelinMissileEntity missile
                && missile.getOwner() != null && missile.getOwner().getVehicle() instanceof XvpVehicle vehicle
                && vehicle.groundLockOnly()) missile.setAttackMode(true);
        if (!(event.getEntity() instanceof WireGuideMissileEntity missile) || missile.getOwner() == null
                || !(missile.getOwner().getVehicle() instanceof XvpVehicle vehicle)
                || !vehicle.getUUID().equals(missile.getLauncherVehicleUUID())) return;
        var guidance = vehicle.guidance;
        var tag = missile.getPersistentData();
        tag.putUUID("XvpLauncher", vehicle.getUUID());
        if (vehicle.getType() == XvpMod.MI_35M.get()) {
            guidance.active = missile;
            vehicle.setWireBusy(true);
        } else if (vehicle.getType() == XvpMod.KURGANETS.get()) {
            var lock = guidance.locks.get(missile.getOwner().getUUID());
            if (lock != null) tag.putUUID("XvpSession", lock.session());
        }
    }

    public static Vec3 aim(WireGuideMissileEntity missile, Vec3 manual) {
        if (missile.level().isClientSide) return manual;
        var tag = missile.getPersistentData();
        if (!tag.hasUUID("XvpLauncher")) return manual;
        var owner = missile.getOwner();
        if (owner == null || !(owner.getVehicle() instanceof XvpVehicle vehicle)
                || !vehicle.getUUID().equals(tag.getUUID("XvpLauncher"))) return missile.getLookAngle();
        var lock = vehicle.guidance.locks.get(owner.getUUID());
        boolean wire = vehicle.getType() == XvpMod.MI_35M.get();
        if (lock == null) return wire ? manual : missile.getLookAngle();
        if (vehicle.getType() == XvpMod.KURGANETS.get() && (!tag.hasUUID("XvpSession")
                || !lock.session().equals(tag.getUUID("XvpSession")))) return missile.getLookAngle();
        Vec3 point = lock.target() == null ? lock.point() : lock.target().getBoundingBox().getCenter();
        return missile.position().vectorTo(point).normalize();
    }
}
