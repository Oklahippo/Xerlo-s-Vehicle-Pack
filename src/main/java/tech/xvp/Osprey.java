package tech.xvp;

import com.atsuishio.superbwarfare.data.vehicle.DefaultVehicleData;
import com.atsuishio.superbwarfare.data.gun.GunData;
import com.atsuishio.superbwarfare.data.vehicle.subdata.EngineType;
import com.atsuishio.superbwarfare.data.vehicle.subdata.VehicleType;
import net.minecraft.network.chat.Component;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.level.Level;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.network.codec.StreamCodec;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import org.joml.Matrix4d;
import org.joml.Vector3d;

/** Switches SBW's native flight profiles at mid-tilt, keeping the current attitude and momentum. */
public class Osprey extends XvpVehicle {
    private static final EntityDataAccessor<Byte> TRAVEL =
            SynchedEntityData.defineId(Osprey.class, EntityDataSerializers.BYTE);
    private static final EntityDataAccessor<Long> ATTITUDE =
            SynchedEntityData.defineId(Osprey.class, EntityDataSerializers.LONG);
    private static final int DURATION = 60;
    private static final int DEPLOY_TIME = 24;
    private static final EntityDataAccessor<Byte> IDWS =
            SynchedEntityData.defineId(Osprey.class, EntityDataSerializers.BYTE);
    private int previousStation, station;
    private float previousSpin, spin, spinSpeed;
    private double lastStationHeat;
    private final long[] attitudeBuffer = new long[4];
    private int nextSample;
    private int pendingSamples;
    private boolean cruising;
    private int lastSwitch = -10;
    private int previousTravel;
    private boolean airplane;
    private DefaultVehicleData original;
    private DefaultVehicleData fixedWing;
    private DefaultVehicleData targetingSource;
    private DefaultVehicleData targetingProfile;
    private boolean renderingTargets;
    private int currentTravel;
    final OspreyCabin cabin = this instanceof Mv75 || this instanceof F35B ? null : new OspreyCabin(this);
    private static final EntityDataAccessor<Boolean> PARKED =
            SynchedEntityData.defineId(Osprey.class, EntityDataSerializers.BOOLEAN);

    private record SwitchMode(int vehicleId) implements CustomPacketPayload {
        static final Type<SwitchMode> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath(XvpMod.ID, "switch_mode"));
        @Override public Type<SwitchMode> type() { return TYPE; }
    }
    private record Board(int vehicleId) implements CustomPacketPayload {
        static final Type<Board> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath(XvpMod.ID, "board"));
        @Override public Type<Board> type() { return TYPE; }
    }

    static void registerControls(RegisterPayloadHandlersEvent event) {
        var registrar = event.registrar("2");
        Guidance.register(registrar);
        registrar.playToServer(Board.TYPE, StreamCodec.of(
                (buffer, message) -> buffer.writeVarInt(message.vehicleId()),
                buffer -> new Board(buffer.readVarInt())),
                (message, context) -> {
                    ServerPlayer player = (ServerPlayer) context.player();
                    if (player.level().getEntity(message.vehicleId()) instanceof Osprey plane
                            && plane.cabin != null) plane.cabin.board(player);
                });
        registrar.playToServer(SwitchMode.TYPE, StreamCodec.of(
                (buffer, message) -> buffer.writeVarInt(message.vehicleId()),
                buffer -> new SwitchMode(buffer.readVarInt())),
                (message, context) -> {
                    ServerPlayer player = (ServerPlayer) context.player();
                    if (player.getVehicle() instanceof Osprey vehicle
                            && vehicle.getId() == message.vehicleId() && vehicle.getNthEntity(0) == player) {
                        vehicle.toggle(player);
                    }
                });
    }

    Osprey(EntityType<?> type, Level level) {
        super(type, level);
    }

    @Override
    public void processInput(short keys) {
        super.processInput((short) (keys & ~0x100));
    }

    void requestSwitch() {
        PacketDistributor.sendToServer(new SwitchMode(getId()));
    }

    void requestBoard() {
        PacketDistributor.sendToServer(new Board(getId()));
    }

    boolean parked() {
        return entityData.get(PARKED);
    }

    @Override
    boolean holdDoors() {
        return cabin != null && parked() && cabin.occupied();
    }

    @Override
    public Vec3 getDismountLocationForPassenger(LivingEntity passenger) {
        if (cabin != null && parked() && onGround() && !isWreck() && getDeltaMovement().lengthSqr() < .0025
                && passenger instanceof ServerPlayer player && player.isAlive() && !player.isSpectator()) {
            Vec3 aisle = cabin.dismount(player, getTagSeatIndex(player));
            if (aisle != null) return aisle;
        }
        return super.getDismountLocationForPassenger(passenger);
    }

    @Override
    public InteractionResult interact(Player player, InteractionHand hand) {
        if (cabin != null && parked() && cabin.inside(player) && player.getMainHandItem().isEmpty()) {
            return InteractionResult.PASS;
        }
        return super.interact(player, hand);
    }

    void boardSeat(ServerPlayer player, int seat) {
        var previous = getEntityIndexOverride();
        setEntityIndexOverride(passenger -> passenger == player ? seat : -1);
        try {
            super.interact(player, InteractionHand.MAIN_HAND);
        } finally {
            setEntityIndexOverride(previous);
        }
    }

    @Override
    public void tick() {
        super.tick();
        syncAttitude();
        if (cabin != null) updateStation();
        if (cabin != null && !level().isClientSide) {
            entityData.set(PARKED, !isWreck() && onGround() && currentTravel == 0
                    && getDeltaMovement().lengthSqr() < .0025);
        }
    }

    private void updateStation() {
        previousStation = station;
        if (!level().isClientSide) {
            boolean deploy = getNthEntity(2) != null && !isWreck() && !onGround() && !isInWater()
                    && clearBelow(station == DEPLOY_TIME ? 3 : 5);
            entityData.set(IDWS, (byte) Mth.clamp(station + (deploy ? 1 : -2), 0, DEPLOY_TIME));
        }
        station = entityData.get(IDWS);
        if (!level().isClientSide) return;
        previousSpin = spin;
        var gun = getGunData("PassengerMachineGun");
        double heat = gun == null ? 0 : gun.heat.get();
        boolean shooting = gun != null && (heat > lastStationHeat || gun.shootAnimationTimer.get() > 0);
        spinSpeed = shooting ? 76 : Math.max(0, spinSpeed - 6);
        lastStationHeat = heat;
        spin += spinSpeed;
    }

    float stationTravel(float partial) {
        return Mth.lerp(partial, previousStation, station) / DEPLOY_TIME;
    }

    float stationSpin(float partial) {
        return Mth.lerp(partial, previousSpin, spin);
    }

    boolean stationReady() {
        return station == DEPLOY_TIME && !isWreck() && (level().isClientSide || !onGround());
    }

    @Override
    protected boolean ready(LivingEntity user, String key) {
        if (!"PassengerMachineGun".equals(key)) return super.ready(user, key);
        return user != null && getSeatIndex(user) == 2 && stationReady();
    }

    @Override
    public boolean canShoot(LivingEntity user) {
        if (cabin != null && user != null && getSeatIndex(user) == 2 && !stationReady()) return false;
        return super.canShoot(user);
    }

    @Override
    public Matrix4d getGunTransform(float partial) {
        if (cabin == null) return super.getGunTransform(partial);
        var mount = getPassengerWeaponStationPosition();
        return getVehicleTransformWithCustomPitch(partial).translate(mount.x, mount.y, mount.z)
                .rotateY(Mth.lerp(partial, getGunYRotO(), getGunYRot()) * Mth.DEG_TO_RAD);
    }

    @Override
    public Matrix4d getPassengerWeaponStationBarrelTransform(float partial) {
        if (cabin == null) return super.getPassengerWeaponStationBarrelTransform(partial);
        var pivot = getPassengerWeaponStationBarrelPosition();
        return getGunTransform(partial).translate(pivot.x, pivot.y, pivot.z)
                .rotateX(Mth.lerp(partial, getGunXRotO(), getGunXRot()) * Mth.DEG_TO_RAD);
    }

    @Override
    public Vec3 getPassengerWeaponStationVector(float partial) {
        if (cabin == null) return super.getPassengerWeaponStationVector(partial);
        var direction = getPassengerWeaponStationBarrelTransform(partial).transformDirection(new Vector3d(0, 0, 1));
        return new Vec3(direction.x, direction.y, direction.z);
    }

    @Override
    public Vec3 getZoomPos(Entity passenger, float partial) {
        if (cabin == null || getSeatIndex(passenger) != 2) return super.getZoomPos(passenger, partial);
        if (!stationReady()) return getCameraPos(passenger, partial);
        var eye = getVehicleTransformWithCustomPitch(partial).transformPosition(new Vector3d(0, .4375, .875));
        return new Vec3(eye.x, eye.y, eye.z).add(getPassengerWeaponStationVector(partial).scale(.32));
    }

    private static long encodeAngle(float degrees) {
        return Math.round(degrees * (65536f / 360)) & 0xffffL;
    }

    private static float decodeAngle(long bits) {
        return (short) bits * (360f / 65536);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (key != ATTITUDE || !level().isClientSide) return;
        attitudeBuffer[nextSample] = entityData.get(ATTITUDE);
        nextSample = (nextSample + 1) % attitudeBuffer.length;
        pendingSamples = Math.min(attitudeBuffer.length, pendingSamples + 1);
    }

    private void syncAttitude() {
        if (level().isClientSide) {
            int oldest = (nextSample + attitudeBuffer.length - pendingSamples) % attitudeBuffer.length;
            long attitude = pendingSamples == 0 ? entityData.get(ATTITUDE) : attitudeBuffer[oldest];
            if (pendingSamples > 0) pendingSamples--;
            setZRot(decodeAngle(attitude));
            setXRot(decodeAngle(attitude >> 16));
            setYRot(decodeAngle(attitude >> 32));
        } else {
            float pitch = Mth.wrapDegrees(getXRot());
            if (Math.abs(pitch) > 90) {
                pitch = Math.copySign(180f, pitch) - pitch;
                setYRot(Mth.wrapDegrees(getYRot() + 180));
                setZRot(getRoll() + 180);
            }
            setXRot(pitch);
            setZRot(Mth.wrapDegrees(getRoll()));
            entityData.set(ATTITUDE, encodeAngle(getYRot()) << 32 | encodeAngle(pitch) << 16 | encodeAngle(getRoll()));
        }
        if (Math.abs(Mth.wrapDegrees(getYRot() - yRotO)) > 90
                && Math.abs(Mth.wrapDegrees(getRoll() - getPrevRoll())) > 90
                && Math.abs(getXRot() + xRotO) > 90) {
            yRotO += 180;
            setPrevRoll(getPrevRoll() + 180);
            xRotO = Math.copySign(180f, xRotO) - xRotO;
        }
        yRotO = getYRot() - Mth.wrapDegrees(getYRot() - yRotO);
        setPrevRoll(getRoll() - Mth.wrapDegrees(getRoll() - getPrevRoll()));
        xRotO = getXRot() - Mth.wrapDegrees(getXRot() - xRotO);
    }

    private void toggle(ServerPlayer pilot) {
        if (tickCount - lastSwitch < 6) return;
        lastSwitch = tickCount;
        if (!cruising && (!powered() || onGround() || !clearBelow(6))) {
            pilot.displayClientMessage(Component.translatable("xvp.v22.low"), true);
            return;
        }
        cruising = !cruising;
        if (cruising) setHoverMode(false);
        pilot.displayClientMessage(Component.translatable(cruising ? "xvp.v22.cruise" : "xvp.v22.vertical"), true);
    }

    private boolean clearBelow(int distance) {
        return level().noCollision(this, getBoundingBox().expandTowards(0, -distance, 0));
    }

    private boolean powered() {
        return getNthEntity(0) != null && getEngineStartOver() && getEngineStart()
                && getEnergy() > 290 && !isWreck() && getHealth() > getMaxHealth() * 0.1f
                && !getMainEngineDamaged() && !isInWater();
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(TRAVEL, (byte) 0);
        builder.define(ATTITUDE, 0L);
        builder.define(PARKED, false);
        builder.define(IDWS, (byte) 0);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putByte("XvpTilt", entityData.get(TRAVEL));
        tag.putBoolean("XvpCruise", cruising);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        currentTravel = Mth.clamp(tag.getByte("XvpTilt"), 0, DURATION);
        previousTravel = currentTravel;
        entityData.set(TRAVEL, (byte) currentTravel);
        cruising = tag.getBoolean("XvpCruise");
        airplane = currentTravel >= DURATION / 2;
        setEngineInfo(null);
    }

    float blend(float partial) {
        float progress = Mth.lerp(partial, previousTravel, currentTravel) / DURATION;
        return progress * progress * (3 - 2 * progress);
    }

    @Override
    public DefaultVehicleData computed() {
        if (renderingTargets) return targetingProfile;
        var base = super.computed();
        if (!airplane) return base;
        if (original != base) {
            fixedWing = base.copy();
            fixedWing.setType(VehicleType.AIRPLANE);
            fixedWing.setEngineType(EngineType.AIRCRAFT);
            fixedWing.setHudType("@Aircraft");
            fixedWing.setMouseSensitivity(0.25f);
            var engine = fixedWing.getEngineInfo();
            engine.remove("Speed");
            engine.addProperty("PitchSpeed", 1);
            engine.addProperty("YawSpeed", 1);
            engine.addProperty("RollSpeed", 1);
            engine.addProperty("SpeedRate", this instanceof F35B ? 1.0 : 0.8);
            engine.addProperty("HasGear", false);
            engine.addProperty("LiftSpeed", 1.2);
            engine.addProperty("EngineSoundVolume", 0.8);
            original = base;
        }
        return fixedWing;
    }

    void renderTargetsOnly(Runnable render) {
        var source = computed();
        if (targetingSource != source) {
            targetingProfile = source.copy();
            targetingProfile.setHudType("xvp:targets_only");
            targetingSource = source;
        }
        renderingTargets = true;
        try {
            render.run();
        } finally {
            renderingTargets = false;
        }
    }

    @Override
    public Component firstPersonAmmoComponent(GunData data, Player player) {
        return getType() == XvpMod.V22.get() && getSeatIndex(player) == 0
                ? Component.empty() : super.firstPersonAmmoComponent(data, player);
    }

    private void switchEngine(boolean wing, boolean active) {
        airplane = wing;
        setEngineInfo(null);
        setDeltaRot(0);
        setHoldTick(0);
        setHoverMode(false);
        setLoiterActive(false);
        setPlaneBreak(0);
        if (level().isClientSide) return;
        float power = active ? getPower() : 0;
        if (wing) {
            setPower(active ? Mth.clamp(power / 0.12f, 0.55f, 1) : 0);
            setGearUp(true);
        } else {
            float collective = active ? Mth.clamp((float) computed().getGravity() / 0.66f, 0.04f, 0.12f) : 0;
            setPower(collective);
            setSynchedPropellerRot(collective);
            setGearUp(false);
            setSynchedGearRot(0);
        }
    }

    @Override
    public void travel() {
        boolean active = powered();
        previousTravel = currentTravel;
        if (!level().isClientSide) {
            if (!active || onGround() || (cruising && !clearBelow(3))) cruising = false;
            entityData.set(TRAVEL, (byte) Mth.clamp(previousTravel + (cruising ? 1 : -1), 0, DURATION));
        }
        currentTravel = entityData.get(TRAVEL);
        boolean wing = currentTravel >= DURATION / 2;
        if (wing != airplane) switchEngine(wing, active);

        float rotor = getPropellerRot();
        boolean initializing = getEngineInfo() == null;
        super.travel();
        if (initializing && getEngineInfo() != null) getEngineInfo().work(this);
        if (airplane) {
            setPropellerRot(rotor + 30 * Mth.clamp(getPower() * 0.12f, 0, 0.12f));
        }
        if (!active || currentTravel == 0 || currentTravel == DURATION || onGround()) return;

        float tilt = blend(1);
        if (airplane) {
            double shortfall = Math.max(0, computed().getGravity() - getDeltaMovement().horizontalDistance() * 0.036);
            setDeltaMovement(getDeltaMovement().add(0, 2 * (1 - tilt) * shortfall, 0));
        } else if (currentTravel > previousTravel) {
            var forward = getViewVector(1).multiply(1, 0, 1).normalize();
            double deficit = Math.max(0, 1.32 - getDeltaMovement().dot(forward));
            setDeltaMovement(getDeltaMovement().add(forward.scale(Math.min(0.24 * tilt, deficit))));
        } else if (currentTravel < previousTravel) {
            double drag = 1 - 0.085 * (1 - tilt * 2);
            setDeltaMovement(getDeltaMovement().multiply(drag, 1, drag));
        }
    }
}
