// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.overlay.VehicleCrosshairOverlay;
import com.atsuishio.superbwarfare.client.overlay.VehicleMainWeaponHudOverlay;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.event.ClientEventHandler;
import com.atsuishio.superbwarfare.init.ModKeyMappings;
import com.atsuishio.superbwarfare.tools.SeekTool;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.client.renderer.projectile.BasicProjectileRenderer;
import net.minecraft.resources.ResourceLocation;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod.EventBusSubscriber;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RenderPlayerEvent;
import net.minecraftforge.client.event.RenderGuiOverlayEvent;
import net.minecraftforge.client.gui.overlay.ForgeGui;
import org.lwjgl.glfw.GLFW;

import java.util.Comparator;
import java.util.List;

/** Keeps renderer registration and all Minecraft client types on the physical client. */
@EventBusSubscriber(modid = XvpMod.ID, value = Dist.CLIENT)
public final class Client {
    private Client() {}

    @SubscribeEvent
    public static void boardCabin(net.minecraftforge.client.event.InputEvent.InteractionKeyMappingTriggered event) {
        var player = Minecraft.getInstance().player;
        if (player == null || !event.isUseItem() || event.getHand() != net.minecraft.world.InteractionHand.MAIN_HAND
                || player.isPassenger() || !player.getMainHandItem().isEmpty()) return;
        for (var plane : player.level().getEntitiesOfClass(Osprey.class, player.getBoundingBox().inflate(6))) {
            if (plane.cabin == null || plane.cabin.target(player) < 0) continue;
            plane.requestBoard();
            event.setCanceled(true);
            return;
        }
    }

    private static boolean pilotView;
    private static float previousYaw;

    @SubscribeEvent
    public static void capturePilotView(TickEvent.RenderTickEvent event) {
        if (event.phase != TickEvent.Phase.START) return;
        var client = Minecraft.getInstance();
        var camera = client.gameRenderer.getMainCamera();
        pilotView = client.player != null && camera.getEntity() == client.player && !camera.isDetached()
                && client.options.getCameraType().isFirstPerson()
                && client.player.getVehicle() instanceof Osprey aircraft && aircraft.getSeatIndex(client.player) == 0;
        if (pilotView) previousYaw = camera.getYRot();
    }

    @SubscribeEvent(priority = EventPriority.HIGHEST)
    public static void stabilizePilotView(net.minecraftforge.client.event.ViewportEvent.ComputeCameraAngles event) {
        if (!pilotView || event.getCamera().isDetached()) return;
        var player = Minecraft.getInstance().player;
        if (player == null || event.getCamera().getEntity() != player
                || !(player.getVehicle() instanceof Osprey aircraft) || aircraft.getSeatIndex(player) != 0) return;
        if (aircraft instanceof F35B jet && BombSight.active(jet)) {
            event.setRoll(0);
            return;
        }
        float partial = (float) event.getPartialTick();
        float yaw = aircraft.getYaw(partial);
        float pitch = aircraft.getViewXRot(partial);
        float bank = aircraft.getRoll(partial);
        float offset = Mth.wrapDegrees(previousYaw - yaw);
        float distance = Math.abs(offset);
        float original = (1f - distance / 90f) * bank
                - Math.copySign(Math.min(distance, 180f - distance) / 90f, offset) * pitch;
        var up = new org.joml.Vector3f(0, 1, 0)
                .rotateZ(bank * Mth.DEG_TO_RAD).rotateX(pitch * Mth.DEG_TO_RAD)
                .rotateY(Mth.wrapDegrees(event.getYaw() - yaw) * Mth.DEG_TO_RAD)
                .rotateX(-event.getPitch() * Mth.DEG_TO_RAD);
        float target = (float) Math.toDegrees(Math.atan2(-up.x, up.y));
        event.setRoll(event.getRoll() + Mth.wrapDegrees(target - original));
    }

    private static int lastAircraft = -1;
    private static int lastSeat = -1;

    @SubscribeEvent
    public static void faceSeatOnEntry(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        var player = Minecraft.getInstance().player;
        if (player == null || !(player.getVehicle() instanceof VehicleEntity vehicle)
                || !(vehicle instanceof Osprey || vehicle instanceof Ly1)) {
            lastAircraft = lastSeat = -1;
            return;
        }
        int seat = vehicle.getSeatIndex(player);
        if (seat < 0 || (lastAircraft == vehicle.getId() && lastSeat == seat)) return;
        lastAircraft = vehicle.getId();
        lastSeat = seat;
        if (seat == 0) return;
        var facing = vehicle.getTransformDirection(1, player);
        float yaw = (float) Math.toDegrees(Math.atan2(-facing.x, facing.z));
        float pitch = (float) Math.toDegrees(Math.atan2(-facing.y, facing.horizontalDistance()));
        player.setYRot(yaw);
        player.setYHeadRot(yaw);
        player.setXRot(pitch);
        player.yRotO = player.yHeadRotO = yaw;
        player.xRotO = pitch;
    }

    @SubscribeEvent(priority = EventPriority.LOW)
    public static void tiltrotorHud(RenderGuiOverlayEvent.Pre event) {
        if (event.getOverlay().overlay() == VehicleCrosshairOverlay.INSTANCE) {
            var minecraft = Minecraft.getInstance();
            if (minecraft.player != null && minecraft.player.getVehicle() instanceof F35B jet
                    && jet.bombSelected() && (ClientEventHandler.zoomVehicle || minecraft.options.getCameraType().isFirstPerson())) {
                event.setCanceled(true);
            }
            return;
        }
        var overlay = VehicleMainWeaponHudOverlay.INSTANCE;
        if (event.getOverlay().overlay() != overlay) return;
        var client = Minecraft.getInstance();
        var player = client.player;
        if (player == null || !(player.getVehicle() instanceof Osprey vehicle) || !overlay.shouldRender()) return;
        int seat = vehicle.getSeatIndex(player);
        if (seat == 0 && vehicle instanceof F35B jet && jet.bombSelected()) {
            if (!BombSight.active(jet)) {
                BombSight.renderLock(jet, event.getGuiGraphics());
                return;
            }
            event.setCanceled(true);
            BombSight.render(jet, event.getGuiGraphics(), event.getPartialTick());
            BombSight.renderLock(jet, event.getGuiGraphics());
            return;
        }
        boolean operator = seat == 2 || vehicle instanceof Mv75 && seat == 3;
        boolean navigator = seat == 1 && "@Aircraft".equals(vehicle.computed().getHudType());
        if (!operator && !navigator) return;
        var gun = vehicle.getGunData(player);
        if (gun == null) return;
        event.setCanceled(true);
        var graphics = event.getGuiGraphics();
        int width = graphics.guiWidth();
        int height = graphics.guiHeight();
        vehicle.renderTargetsOnly(() -> overlay.render((ForgeGui) client.gui, graphics, event.getPartialTick(), width, height));
        VehicleMainWeaponHudOverlay.renderWeaponInfoFirst(graphics, vehicle, player, gun, client.font, width, height, vehicle.getHudColor());
    }

    public static boolean transportPilot(VehicleEntity vehicle, int seat) {
        return seat == 0 && vehicle.getType() == XvpMod.V22.get();
    }

    public static boolean assistedSelected() {
        var player = Minecraft.getInstance().player;
        return player != null && player.getVehicle() instanceof XvpVehicle vehicle
                && vehicle.assisted(vehicle.getGunName(vehicle.getSeatIndex(player)));
    }

    private static Guidance.Aim lastAim;
    private static int lastSent;
    private static boolean waitForRelease;

    public static boolean trackingAim() {
        return lastAim != null && lastAim.target() >= 0 && assistedSelected()
                && lastAim.vehicle() == Minecraft.getInstance().player.getVehicle().getId();
    }

    public static boolean aimCandidate(net.minecraft.world.entity.Entity target) {
        var player = Minecraft.getInstance().player;
        return !waitForRelease && player != null && player.getVehicle() instanceof XvpVehicle vehicle
                && vehicle.assistedTarget(target)
                && (lastAim == null || lastAim.vehicle() != vehicle.getId()
                || lastAim.target() < 0 || lastAim.target() == target.getId());
    }

    public static boolean blockReacquisition() {
        return waitForRelease && assistedSelected() && ModKeyMappings.VEHICLE_SEEK.isDown();
    }

    public static void updateAim(net.minecraft.world.entity.player.Player player) {
        if (!(player.getVehicle() instanceof XvpVehicle vehicle) || !assistedSelected()) {
            lastAim = null;
            waitForRelease = false;
            return;
        }
        var target = ClientEventHandler.seekingEntityVehicle;
        var point = ClientEventHandler.lockingPosVehicle;
        if (target != null && !vehicle.assistedTarget(target)) {
            ClientEventHandler.INSTANCE.seekFailure(player);
            target = null;
            point = null;
        }
        if (target == null && point != null) {
            var camera = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition();
            var end = point.add(camera.vectorTo(point).normalize().scale(0.1));
            var hit = player.level().clip(new net.minecraft.world.level.ClipContext(camera, end,
                    net.minecraft.world.level.ClipContext.Block.VISUAL,
                    net.minecraft.world.level.ClipContext.Fluid.ANY, player));
            if (hit.getType() == net.minecraft.world.phys.HitResult.Type.MISS
                    || hit.getLocation().distanceToSqr(point) > 1) {
                ClientEventHandler.INSTANCE.seekFailure(player);
                point = null;
            }
        }
        boolean pressed = ModKeyMappings.VEHICLE_SEEK.isDown();
        boolean held = pressed && Minecraft.getInstance().screen == null;
        if (!pressed) waitForRelease = false;
        else if (trackingAim() && (!held || (lastAim.target() == 0
                ? target != null || !lastAim.point().equals(point)
                : target == null || lastAim.target() != target.getId()))) {
            waitForRelease = true;
            ClientEventHandler.INSTANCE.seekFailure(player);
        }
        if (held && !waitForRelease && (target != null || point != null)) {
            ClientEventHandler.lockingEntityVehicle = target;
            ClientEventHandler.lockOnVehicle = true;
        } else {
            if (ClientEventHandler.lockOnVehicle) ClientEventHandler.INSTANCE.seekFailure(player);
            target = null;
            point = null;
        }
        int id = target != null ? target.getId() : point != null ? 0 : -1;
        var aim = new Guidance.Aim(vehicle.getId(), id, point == null ? net.minecraft.world.phys.Vec3.ZERO : point);
        if (!aim.equals(lastAim) || id >= 0 && player.tickCount - lastSent >= 4) {
            Osprey.CONTROLS.sendToServer(aim);
            lastSent = player.tickCount;
            lastAim = aim;
        }
    }

    @SubscribeEvent
    public static void switchFlightMode(net.minecraftforge.client.event.InputEvent.Key event) {
        if (event.getAction() == GLFW.GLFW_PRESS && ModKeyMappings.MOVE_CTRL.matches(event.getKey(), event.getScanCode())) {
            requestTilt();
        }
    }

    @SubscribeEvent
    public static void switchFlightModeMouse(net.minecraftforge.client.event.InputEvent.MouseButton.Post event) {
        if (event.getAction() == GLFW.GLFW_PRESS && ModKeyMappings.MOVE_CTRL.matchesMouse(event.getButton())) {
            requestTilt();
        }
    }

    private static void requestTilt() {
        Minecraft client = Minecraft.getInstance();
        if (client.screen == null && client.player != null && client.player.getVehicle() instanceof Osprey vehicle
                && vehicle.getSeatIndex(client.player) == 0) {
            vehicle.requestSwitch();
        }
    }

    @SubscribeEvent
    public static void fitPantherCrew(RenderPlayerEvent.Pre event) {
        var player = event.getEntity();
        if (!(player.getVehicle() instanceof XvpVehicle vehicle)
                || !(vehicle instanceof Kf51 || vehicle instanceof Object787)) return;
        int seat = vehicle.getSeatIndex(player);
        float scale = vehicle instanceof Object787
                ? switch (seat) { case 0 -> 0.58f; case 1 -> 0.8f; default -> 0.64f; }
                : (seat == 0 ? 0.69f : 0.76f);
        event.getPoseStack().scale(scale, scale, scale);
    }

    static boolean panorama() {
        var client = Minecraft.getInstance();
        return client.screen == null && client.isWindowActive() && client.options.getCameraType().isFirstPerson()
                && GLFW.glfwGetMouseButton(client.getWindow().getWindow(), GLFW.GLFW_MOUSE_BUTTON_RIGHT)
                == GLFW.GLFW_PRESS;
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void filterGroundLocks(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        var minecraft = Minecraft.getInstance();
        var player = minecraft.player;
        BombSight.tick(minecraft);
        if (player == null || !(player.getVehicle() instanceof XvpVehicle vehicle)
                || !vehicle.groundLockOnly()
                || !vehicle.requiresGuidedLock(vehicle.getGunName(vehicle.getSeatIndex(player)))) return;
        var overlay = VehicleMainWeaponHudOverlay.INSTANCE;
        var candidates = overlay.getEntities();
        if (candidates != null && !candidates.isEmpty()) {
            overlay.setEntities(candidates.stream().filter(vehicle::guidedTarget).toList());
        }
        var nearest = ClientEventHandler.nearestEntityVehicle;
        if (nearest != null && !vehicle.guidedTarget(nearest)) {
            var camera = minecraft.gameRenderer.getMainCamera().getPosition();
            var direction = vehicle.getSeekVec(player, 1f);
            var valid = overlay.getEntities();
            ClientEventHandler.nearestEntityVehicle = valid == null || direction == null ? null
                    : valid.stream().min(Comparator.comparingDouble(
                            target -> SeekTool.calculateAngle(camera, direction, target))).orElse(null);
            if (ClientEventHandler.seekingEntityVehicle == nearest && ClientEventHandler.seekingTimeVehicle == 1
                    && ClientEventHandler.nearestEntityVehicle != null) {
                ClientEventHandler.seekingEntityVehicle = ClientEventHandler.nearestEntityVehicle;
            }
        }
        var seeking = ClientEventHandler.seekingEntityVehicle;
        var locked = ClientEventHandler.lockingEntityVehicle;
        if ((seeking != null && !vehicle.guidedTarget(seeking)) || (locked != null && !vehicle.guidedTarget(locked))) {
            ClientEventHandler.INSTANCE.seekFailure(player);
        }
    }

    @EventBusSubscriber(modid = XvpMod.ID, value = Dist.CLIENT, bus = EventBusSubscriber.Bus.MOD)
    public static final class Renderers {
        @SubscribeEvent
        public static void register(EntityRenderersEvent.RegisterRenderers event) {
            event.registerEntityRenderer(XvpMod.ZBD_100.get(), ctx -> new Tracks(ctx, Tracks.ZBD100));
            event.registerEntityRenderer(XvpMod.KF51.get(), ctx -> new Tracks(ctx, Tracks.KF51));
            event.registerEntityRenderer(XvpMod.OBJECT_787.get(), ctx -> new Tracks(ctx, Tracks.OBJECT_787));
            event.registerEntityRenderer(XvpMod.M1E3.get(), ctx -> new Tracks(ctx, Tracks.ABRAMS));
            var atlas = new ResourceLocation(XvpMod.ID, "textures/bedrock/vehicle/zbd_100.png");
            for (var bomb : List.of(XvpMod.JDAM.get(), XvpMod.SDB2.get())) {
                event.registerEntityRenderer(bomb, ctx -> new BasicProjectileRenderer<GuidedBomb>(ctx) {
                    @Override public ResourceLocation getTextureLocation(GuidedBomb entity) {
                        return entity.asset("textures", ".png");
                    }
                });
            }
            event.registerEntityRenderer(XvpMod.LOITERING.get(), ctx -> new BasicProjectileRenderer<LoiteringMunition>(ctx) {
                @Override public ResourceLocation getTextureLocation(LoiteringMunition entity) { return atlas; }
            });
            event.registerEntityRenderer(XvpMod.DRONE.get(), ctx -> new BasicProjectileRenderer<HeavyDrone>(ctx) {
                @Override public ResourceLocation getTextureLocation(HeavyDrone entity) { return atlas; }
            });
            event.registerEntityRenderer(XvpMod.RAH_66.get(), Moving::new);
            event.registerEntityRenderer(XvpMod.V22.get(), Moving::new);
            event.registerEntityRenderer(XvpMod.HAWK.get(), Moving::new);
            event.registerEntityRenderer(XvpMod.MV75.get(), Moving::new);
            event.registerEntityRenderer(XvpMod.F35B.get(), Moving::new);
            event.registerEntityRenderer(XvpMod.LY1.get(), LaserTruck::new);
            event.registerEntityRenderer(XvpMod.COMANCHE_BEAST.get(), Moving::new);
            event.registerEntityRenderer(XvpMod.MI_35M.get(), Moving::new);
            event.registerEntityRenderer(XvpMod.BORSUK.get(), ctx -> new Tracks(ctx, Tracks.BORSUK));
            event.registerEntityRenderer(XvpMod.KURGANETS.get(), ctx -> new Tracks(ctx, Tracks.KURGANETS));
        }
    }

    /** Adds door and store animations after SBW applies its turret and recoil transforms. */
    private static final class LaserTruck extends Moving {
        LaserTruck(EntityRendererProvider.Context context) {
            super(context);
        }

        @Override
        public boolean hideForTurretControllerWhileZooming() {
            return true;
        }

        @Override
        public void customLaserLength(List<? extends BoneState> lasers, VehicleEntity entity, float partialTick) {
            super.customLaserLength(lasers, entity, partialTick);
            // Match SBW PrismTankRenderer's beam cross-section after its shared interpolation.
            for (var laser : lasers) laser.yScale = 2.8f * laser.xScale;
        }
    }

    private static class Moving extends BasicVehicleRenderer {
        private static final String[] PANES = {
            "pane_glass_front", "pane_glass_rear", "pane_nose_hatch", "pane_pilot_hatch",
            "pane_hull", "pane_door_upper_port", "pane_door_upper_starboard"
        };

        @Override
        public com.atsuishio.superbwarfare.entity.vehicle.VehicleModelEntry getCurrentModelEntry(
                PoseStack stack, VehicleEntity vehicle) {
            var entries = vehicle.getModelEntries();
            if (entries == null || entries.size() != 5
                    || com.atsuishio.superbwarfare.tools.RenderDistanceHelper.isInGui()) {
                return super.getCurrentModelEntry(stack, vehicle);
            }
            // Use the camera position before any model-local PoseStack translations.
            double d2 = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition()
                    .distanceToSqr(vehicle.position());
            int distance = d2 >= 64*64 ? 64 : d2 >= 32*32 ? 32 : d2 >= 24*24 ? 24 : d2 >= 16*16 ? 16 : 0;
            for (var entry : entries) {
                if (distance == 0 ? !entry.isLOD() : entry.getLodDistance() == distance) return entry;
            }
            return super.getCurrentModelEntry(stack, vehicle);
        }

        Moving(EntityRendererProvider.Context context) {
            super(context);
        }

        /** SBW preserves move_ bones during baking. Angles here use model-local degrees. */
        private static void rotate(VehicleModelInstance model, String name, float x, float y, float z) {
            var bone = model.getBone("move_" + name);
            if (bone != null) {
                bone.rotation.rotateXYZ(x * Mth.DEG_TO_RAD, y * Mth.DEG_TO_RAD, z * Mth.DEG_TO_RAD);
            }
        }

        private static void show(VehicleModelInstance model, String name, boolean visible) {
            var bone = model.getBone("move_" + name);
            if (bone != null) {
                bone.visible = visible;
            }
        }

        /** SBW fires index ammo - 1. Each visible bone must match the same ShootPos index. */
        private static void stores(VehicleModelInstance model, String prefix, int capacity, int ammo) {
            for (int i = 0; i < capacity; i++) {
                show(model, prefix + i, i < ammo);
            }
        }

        @Override
        public void transformCustomModelPart(VehicleEntity entity, VehicleModelInstance model,
                                             PoseStack stack, float yaw, float partialTick) {
            super.transformCustomModelPart(entity, model, stack, yaw, partialTick);
            if (entity instanceof Ly1 truck) {
                show(model, "detail0", true);
                animateTruck(truck, model, partialTick, truck.doorProgress(partialTick));
                return;
            }
            if (!(entity instanceof XvpVehicle vehicle)) {
                return;
            }
            vehicle.fire.sample(vehicle, partialTick);
            float open = vehicle.doorProgress(partialTick);
            // Only opaque hulls can hide a closed interior. Glazed cabins keep their LOD furniture.
            if (vehicle instanceof Kf51 || vehicle instanceof Zbd100 || vehicle.getType() == XvpMod.KURGANETS.get()) {
                var camera = Minecraft.getInstance().gameRenderer.getMainCamera();
                boolean inside = !camera.isDetached() && camera.getEntity() != null
                        && camera.getEntity().getVehicle() == vehicle;
                boolean detail = inside || open > 0;
                show(model, "detail0", detail);
                if (vehicle instanceof Kf51 || vehicle instanceof Zbd100) show(model, "detail1", detail);
            } else {
                show(model, "detail0", true);
                if (vehicle instanceof Osprey) {
                    show(model, "detail1", true);
                    show(model, "detail2", true);
                }
            }
            if (vehicle instanceof F35B lightning) {
                animateLightning(lightning, model, partialTick, open);
                if (BombSight.active(lightning) && !exterior(lightning)) model.getBone("root").visible = false;
            } else if (vehicle instanceof M1E3 abrams) {
                animateAbrams(abrams, model, partialTick, open);
            } else if (vehicle instanceof Object787 gadyuka) {
                Object787Animation.apply(gadyuka, model, partialTick, open);
                stores(model, "rocket", 12, vehicle.getAmmoCount("Rocket"));
                var camera = Minecraft.getInstance().gameRenderer.getMainCamera();
                boolean interior = open > 0 || !camera.isDetached() && camera.getEntity() != null
                        && camera.getEntity().getVehicle() == vehicle;
                show(model, "driver_interior", interior);
                show(model, "commander_interior", interior);
                show(model, "gunner_interior", interior);
            } else if (vehicle instanceof Kf51 panther) {
                Kf51Animation.apply(panther, model, partialTick, open);
                stores(model, "round", 4, vehicle.getAmmoCount("Missile"));
                var player = Minecraft.getInstance().player;
                if (player != null && player.getVehicle() == panther && panther.getSeatIndex(player) == 1
                        && ClientEventHandler.zoomVehicle) {
                    model.getBone("root").visible = false;
                }
            } else if (vehicle instanceof Zbd100 zbd) {
                ZbdAnimation.apply(zbd, model, partialTick, open);
                stores(model, "round", 6, zbd.getAmmoCount("Missile"));
                show(model, "drone_L", zbd.droneVisible(false));
                show(model, "drone_R", zbd.droneVisible(true));
            } else if (vehicle instanceof Mv75 valor) {
                TiltrotorAnimation.apply(valor, model, partialTick, open);
                show(model, "nsm", valor.getAmmoCount("NSM") > 0);
                stores(model, "wolf", 2, valor.getAmmoCount("RedWolf"));
            } else if (vehicle instanceof Osprey osprey) {
                animateOsprey(osprey, model, partialTick, open);
                if (osprey instanceof OspreyHawk hawk) {
                    rotate(model, "cluster", 0, 0, hawk.cannonSpin(partialTick));
                    stores(model, "rocket", 38, hawk.getAmmoCount("Rocket"));
                    stores(model, "at", 8, hawk.getAmmoCount("DriverMissile"));
                    stores(model, "air", 2, hawk.getAmmoCount("AirMissile"));
                }
            } else if (vehicle instanceof Comanche comanche) {
                animateComanche(comanche, model, partialTick, open);
                rotate(model, "feed_main", 0, 0, comanche.cannonSpin(partialTick));
            } else if (vehicle.getType() == XvpMod.MI_35M.get()) {
                animateHelicopter(vehicle, model, partialTick, open);
            } else if (vehicle.getType() == XvpMod.KURGANETS.get()) {
                stores(model, "round", 4, vehicle.getAmmoCount("Missile"));
                // The inset door travels with its parent ramp. The rear roof hatch stays shut.
                rotate(model, "rear_ramp", 110 * open, 0, 0);
                rotate(model, "driver_hatch", 0, 0, 88 * open);
                rotate(model, "commander_hatch", 0, 0, -88 * open);
            } else if (vehicle.getType() == XvpMod.BORSUK.get()) {
                Minecraft client = Minecraft.getInstance();
                show(model, "pane_ramp", client.player == null || client.player.getVehicle() != vehicle
                        || !client.options.getCameraType().isFirstPerson());
                stores(model, "round", 2, vehicle.getAmmoCount("Missile"));
                rotate(model, "ramp", 123 * open, 0, 0);
                rotate(model, "driver_lid", 95 * open, 0, 0);
            }
            if (vehicle instanceof Kf51) {
                slide(model, "move_feed_main", 6.4f * vehicle.fire.kick(XvpVehicle.MAIN_FIRE));
            } else if (vehicle instanceof F35B) {
                rotate(model, "feed_main", 0, 0, vehicle.cannonSpin(partialTick));
            } else if (!(vehicle instanceof Comanche)) {
                slide(model, "move_feed_main", 1.85f * vehicle.fire.kick(XvpVehicle.MAIN_FIRE));
            }
            slide(model, "move_feed_coax", .65f * vehicle.fire.kick(XvpVehicle.COAX_FIRE));
            slide(model, "move_feed_station", .84f * vehicle.fire.kick(XvpVehicle.STATION_FIRE));
        }

        private static void slide(VehicleModelInstance model, String key, float distance) {
            if (distance <= 0) return;
            var bone = model.getBone(key);
            if (bone != null) bone.z += distance;
        }

        private static boolean exterior(VehicleEntity vehicle) {
            var camera = Minecraft.getInstance().gameRenderer.getMainCamera();
            return camera.isDetached() || camera.getEntity() == null || camera.getEntity().getVehicle() != vehicle;
        }

        private static void animateAbrams(M1E3 tank, VehicleModelInstance model, float partial, float open) {
            var motion = VehicleMotion.ABRAMS;
            motion.play(model, "hatches_open", open);
            motion.play(model, "sight_open", tank.sightProgress(partial));
            float lift = tank.liftProgress(partial);
            if (lift > 0) motion.play(model, "ride_height", lift);
            float age = tank.fire.age(XvpVehicle.MAIN_FIRE);
            if (age < 21) motion.play(model, "main_fire", age / 21);
            motion.play(model, "rws_burst", .291667f + .145833f * tank.fire.kick(XvpVehicle.STATION_FIRE));
            show(model, "round0", tank.getAmmoCount("Missile") > 0 && !tank.isWreck());
            if (tank.isWreck()) return;
            var observer = tank.getNthEntity(2);
            if (observer != null) {
                var view = observer.getViewVector(partial);
                var local = tank.getTurretTransform(partial).invert()
                        .transformDirection(view.x, view.y, view.z, new org.joml.Vector3d());
                float heading = (float) Math.atan2(local.x, local.z) * Mth.RAD_TO_DEG;
                float elevation = (float) Math.atan2(local.y, Math.hypot(local.x, local.z)) * Mth.RAD_TO_DEG;
                rotate(model, "optic_yaw", 0, heading, 0);
                rotate(model, "optic_pitch", Mth.clamp(elevation, -30, 60), 0, 0);
            }
        }

        private static void animateTruck(Ly1 truck, VehicleModelInstance model, float partial, float open) {
            VehicleMotion.LASER.play(model, "ly_1.access", open);
            boolean outside = exterior(truck);
            show(model, "pane_cab", outside);
            show(model, "pane_door_L", outside);
            show(model, "pane_door_R", outside);
            float turn = Mth.clamp(Mth.lerp(partial, truck.getRudderRotO(), truck.getRudderRot()) / .35f, -1, 1);
            float left = turn * (turn > 0 ? 21 : 17);
            float right = turn * (turn > 0 ? 17 : 21);
            rotate(model, "steer_1L", 0, left, 0);
            rotate(model, "steer_1R", 0, right, 0);
            rotate(model, "steer_2L", 0, left * .76f, 0);
            rotate(model, "steer_2R", 0, right * .76f, 0);
            rotate(model, "steering_wheel", 0, 0, -80 * turn);
        }

        private static void animateLightning(F35B jet, VehicleModelInstance model, float partial, float open) {
            float flight = jet.blend(partial);
            var motion = VehicleMotion.LIGHTNING;
            motion.play(model, "gear_down", 1 - flight);
            motion.play(model, "vtol_enter", jet.liftProgress(partial));
            motion.play(model, "canopy_open", open);
            motion.play(model, "probe_out", open);
            motion.play(model, "bays_open", jet.bayProgress(partial));
            show(model, "pane_canopy", false);
            rotate(model, "lift_rotor", 0, jet.fanAngle(partial), 0);
            float wheels = jet.wheelTravel(partial) * Mth.RAD_TO_DEG;
            rotate(model, "nose_wheel", wheels / 4.576f, 0, 0);
            rotate(model, "wheel_L", wheels / 6.14f, 0, 0);
            rotate(model, "wheel_R", wheels / 6.14f, 0, 0);
            float left = Mth.lerp(partial, jet.getFlap1LRotO(), jet.getFlap1LRot());
            float right = Mth.lerp(partial, jet.getFlap1RRotO(), jet.getFlap1RRot());
            float pitch = flight * (left + right) * -.8f;
            float roll = flight * (right - left) / 30f;
            float rudder = flight * Mth.lerp(partial, jet.getFlap3RotO(), jet.getFlap3Rot()) * .32f;
            float brake = flight * Mth.clamp(jet.getPlaneBreak() / 15f, 0, 1);
            rotate(model, "flaperon_R", 21 * roll + 29 * brake, 0, 0);
            rotate(model, "flaperon_L", -21 * roll + 29 * brake, 0, 0);
            rotate(model, "leading_flap_L", -19 * brake, 0, 0);
            rotate(model, "leading_flap_R", -19 * brake, 0, 0);
            rotate(model, "stabilator_R", pitch - 11 * roll, 0, 0);
            rotate(model, "stabilator_L", pitch + 11 * roll, 0, 0);
            rotate(model, "rudder_R", 0, rudder, 0);
            rotate(model, "rudder_L", 0, rudder, 0);
            stores(model, "air", 2, jet.getAmmoCount("AirMissile"));
            stores(model, "radar", 2, jet.getAmmoCount("RadarMissile"));
            stores(model, "bomb", 4, jet.getAmmoCount("Bomb"));
            stores(model, "sdb", 4, jet.getAmmoCount("SDB2"));
        }

        @Override
        public void renderCustomPart(VehicleEntity entity, VehicleModelInstance model, PoseStack stack,
                                     float yaw, float partial, MultiBufferSource buffer, int light) {
            super.renderCustomPart(entity, model, stack, yaw, partial, buffer, light);
            if (entity instanceof XvpVehicle vehicle && !vehicle.isWreck() && exterior(vehicle)) {
                MuzzleFlash.draw(vehicle, model, stack, buffer);
            }
            if (entity instanceof F35B jet && exterior(jet)) {
                WindowLayer.draw(model, stack, buffer, light, getTextureLocation(entity), "move_pane_canopy");
            }
        }

        private static boolean spinRotors(XvpVehicle vehicle) {
            return vehicle.getModelEntries().size() != 5 || Minecraft.getInstance().gameRenderer
                    .getMainCamera().getPosition().distanceToSqr(vehicle.position()) < 32 * 32;
        }

        private static void animateOsprey(Osprey vehicle, VehicleModelInstance model, float partial, float open) {
            float travel = vehicle.stationTravel(partial);
            float doors = Math.min(1, travel * 4);
            float drop = Mth.clamp((travel - .25f) * 1.6f, 0, 1);
            float tracking = Mth.clamp((travel - .875f) * 8, 0, 1);
            float heading = Mth.wrapDegrees(Mth.lerp(partial, vehicle.getGunYRotO(), vehicle.getGunYRot())) * tracking;
            float elevation = -Mth.lerp(partial, vehicle.getGunXRotO(), vehicle.getGunXRot()) * tracking;
            for (String name : List.of("idws_yaw", "idws_sensor")) {
                var assembly = model.getBone("move_" + name);
                if (assembly == null) continue;
                assembly.visible = drop > 0;
                assembly.y += (1 - drop) * 10;
                rotate(model, name, 0, heading, 0);
            }
            for (String side : List.of("L", "R")) {
                var hatch = model.getBone("move_idws_hatch_" + side);
                if (hatch != null) hatch.x += (side.equals("L") ? 1 : -1) * 7 * doors;
            }
            rotate(model, "idws_pitch", elevation, 0, 0);
            rotate(model, "idws_eye", elevation, 0, 0);
            rotate(model, "idws_spin", 0, 0, vehicle.stationSpin(partial));
            Minecraft client = Minecraft.getInstance();
            boolean exterior = client.player == null || client.player.getVehicle() != vehicle
                    || !client.options.getCameraType().isFirstPerson();
            show(model, "windshield", exterior);
            show(model, "entry_glass", exterior);
            float tilt = vehicle.blend(partial);
            TiltrotorAnimation.tracks(model, false, tilt, open);
            float rotor = Mth.lerp(partial, vehicle.getPropellerRotO(), vehicle.getPropellerRot());
            float pitch = Mth.lerp(partial, vehicle.getFlap2LRotO(), vehicle.getFlap2LRot());
            float yaw = Mth.lerp(partial, vehicle.getFlap3RotO(), vehicle.getFlap3Rot());
            rotate(model, "elevator", tilt * pitch, 0, 0);
            for (String side : List.of("L", "R")) {
                int sign = side.equals("R") ? 1 : -1;
                rotate(model, "nacelle_" + side, -86.7f * tilt, 0, 0);
                if (spinRotors(vehicle)) rotate(model, "rotor_" + side, 0, -sign * rotor * 0.32f * Mth.RAD_TO_DEG, 0);
                float flap = sign > 0 ? Mth.lerp(partial, vehicle.getFlap1RRotO(), vehicle.getFlap1RRot())
                        : Mth.lerp(partial, vehicle.getFlap1LRotO(), vehicle.getFlap1LRot());
                rotate(model, "flaperon_in_" + side, Mth.lerp(tilt, 45, flap * 0.6f), 0, 0);
                rotate(model, "flaperon_out_" + side, Mth.lerp(tilt, 40, flap), 0, 0);
                rotate(model, "rudder_" + side, 0, yaw * tilt * 0.25f, 0);
            }
        }

        private static void animateComanche(Comanche vehicle, VehicleModelInstance model,
                                            float partialTick, float open) {
            ComancheAnimation.apply(vehicle, model, partialTick, open);
            float rotor = Mth.lerp(partialTick, vehicle.getPropellerRotO(), vehicle.getPropellerRot());
            if (!vehicle.isWreck() && spinRotors(vehicle)) {
                rotate(model, "main_rotor", 0, -rotor * Mth.RAD_TO_DEG, 0);
                rotate(model, "fenestron", 4 * rotor * Mth.RAD_TO_DEG, 0, 0);
            }
            if (vehicle.hasStubWings()) {
                stores(model, "rocket", 38, vehicle.getAmmoCount("Rocket"));
                stores(model, "air", 2, vehicle.getAmmoCount("AirMissile"));
            }
            stores(model, "at", 6, vehicle.getAmmoCount("DriverMissile"));
            Minecraft client = Minecraft.getInstance();
            boolean outside = client.player == null || client.player.getVehicle() != vehicle
                    || !client.options.getCameraType().isFirstPerson();
            show(model, "pane_03_clear_canopy", outside);
            show(model, "pane_canopy_front_L", outside);
            show(model, "pane_canopy_rear_L", outside);
            show(model, "hud_pilot", outside);
            show(model, "hud_observer", outside);
        }

        private static void animateHelicopter(XvpVehicle vehicle, VehicleModelInstance model,
                                              float partialTick, float open) {
            if (!vehicle.isWreck() && spinRotors(vehicle)) {
                float angle = Mth.lerp(partialTick, vehicle.getPropellerRotO(), vehicle.getPropellerRot());
                var main = model.getBone("move_propeller");
                var tail = model.getBone("move_tailPropeller");
                if (main != null) {
                    main.rotation.rotateY(angle);
                }
                if (tail != null) {
                    tail.rotation.rotateX(6 * angle);
                }
            }
            // Both crew seats share the DriverMissile magazine.
            stores(model, "round", 8, vehicle.getAmmoCount("DriverMissile"));
            stores(model, "rocket", 40, vehicle.getAmmoCount("Rocket"));

            Minecraft client = Minecraft.getInstance();
            boolean inside = client.player != null && client.player.getVehicle() == vehicle
                    && client.options.getCameraType().isFirstPerson();
            for (String pane : PANES) {
                show(model, pane, !inside);
            }
            rotate(model, "door_upper_port", 0, 0, 103 * open);
            rotate(model, "door_lower_port", 0, 0, -125 * open);
            rotate(model, "door_upper_starboard", 0, 0, -103 * open);
            rotate(model, "door_lower_starboard", 0, 0, 125 * open);
            rotate(model, "nose_hatch", 0, 0, -66 * open);
            rotate(model, "pilot_hatch", 0, 65 * open, 0);
        }
    }

    /** Samples a closed Y/Z path in Bedrock units relative to the top-front pivot. */
    private static final class Tracks extends Moving {
        private static final int LINKS = 40;
        private static final float PHASE_PERIOD = 100f;
        private static final float LINK_LENGTH = 6f;
        private static final float JOINT_OVERLAP = .62f;
        private static final double[][] KURGANETS = {
            {0, 0}, {0, 91}, {-.58, 93.95}, {-2.7, 96.15}, {-5.13, 96.85},
            {-7.9, 96.14}, {-9.19, 95.1}, {-17.16, 85.94}, {-18.24, 84.1},
            {-18.45, 82.3}, {-18.45, 11.6}, {-18.18, 9.7}, {-17.7, 8.6},
            {-9.95, -3.68}, {-7.9, -5.43}, {-5.13, -6.15}, {-2.35, -5.38}, {-.54, -3.1}, {0, 0}
        };
        private static final double[][] BORSUK = {
            {-.5, 0}, {-.5, 89.65}, {-1.35, 92.76}, {-3.69, 94.96}, {-6.72, 95.77},
            {-9.74, 95.02}, {-12.32, 92.25}, {-16.78, 80.71}, {-17.2, 78.4},
            {-17.2, 13.6}, {-16.95, 11.72}, {-12.44, -2.64}, {-9.76, -5.82},
            {-6.72, -6.62}, {-3.65, -5.82}, {-1.35, -3.64}, {-.5, 0}
        };
        private static final double[][] ZBD100 = {
            {0, 0}, {0, 94.6}, {-.65, 97.3}, {-2.68, 99.25}, {-5.37, 99.95},
            {-8, 99.24}, {-10.15, 96.92}, {-16.39, 84.3}, {-16.75, 82.05},
            {-16.75, 10.8}, {-16.37, 8.4}, {-10.11, -2.97}, {-8.05, -5.12},
            {-5.11, -5.91}, {-2.4, -5.2}, {-.48, -2.92}, {0, 0}
        };
        private static final double[][] ABRAMS = VehicleMotion.readPose("m1e3_track", double[][].class);
        private static final double[][] OBJECT_787 = {
            {0, 0}, {0, 91.106}, {-.65, 93.65}, {-2.55, 95.5}, {-5.28, 96.01},
            {-7.47, 95.43}, {-10.03, 93.39}, {-17.4, 82.14}, {-18.048, 78.97},
            {-18.048, 11.57}, {-17.4, 8.29}, {-9.44, -2.52}, {-6.71, -4.26},
            {-3.48, -4.3}, {-.92, -2.49}, {0, 0}
        };
        private static final double[][] KF51 = {
            {0, 0}, {0, 101.68}, {-.64, 103.52}, {-2, 105.28}, {-3.92, 106.2},
            {-6.08, 106.12}, {-8.08, 105.28}, {-9.6, 103.92}, {-16.5, 93.47},
            {-17.58, 91.52}, {-18.1, 89.68}, {-18.24, 87.49}, {-18.24, 9.84},
            {-17.64, 7.28}, {-16.46, 5.46}, {-9.94, -2.74}, {-8.16, -4.4},
            {-6.24, -5.28}, {-4.32, -5.36}, {-2.4, -4.64}, {-.88, -3.12}, {0, 0}
        };
        private final double[][] path;
        private final double[] offsets;

        Tracks(EntityRendererProvider.Context context, double[][] path) {
            super(context);
            this.path = path;
            offsets = new double[path.length];
            // Arc length keeps links equally spaced through bends and long straight runs.
            for (int i = 1; i < path.length; i++) {
                offsets[i] = offsets[i - 1] + Math.hypot(
                        path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
            }
        }

        private float sample(float phase, int axis) {
            double distance = phase * offsets[path.length - 1] / PHASE_PERIOD;
            int i = 0;
            while (i < path.length - 2 && offsets[i + 1] < distance) {
                i++;
            }
            double[] from = path[i];
            double[] to = path[i + 1];
            double fraction = (distance - offsets[i]) / (offsets[i + 1] - offsets[i]);
            return (float) (from[axis] + (to[axis] - from[axis]) * fraction);
        }

        @Override
        public float getTrackDistance() {
            return PHASE_PERIOD / LINKS;
        }

        @Override
        public float getBoneMoveY(float phase) {
            return sample(phase, 0);
        }

        @Override
        public float getBoneMoveZ(float phase) {
            return sample(phase, 1);
        }

        @Override
        public void transformCustomModelPart(VehicleEntity entity, VehicleModelInstance model,
                                             PoseStack stack, float yaw, float partialTick) {
            super.transformCustomModelPart(entity, model, stack, yaw, partialTick);
            var groups = model.getBoneGroups();
            alignLinks(groups.getLeftTrackMove());
            alignLinks(groups.getRightTrackMove());
        }

        private static void alignLinks(List<BoneState> links) {
            if (links.isEmpty()) return;
            float firstY = links.get(0).y;
            float firstZ = links.get(0).z;
            for (int index = 0; index < links.size(); index++) {
                var link = links.get(index);
                boolean last = index + 1 == links.size();
                float rise = (last ? firstY : links.get(index + 1).y) - link.y;
                float run = (last ? firstZ : links.get(index + 1).z) - link.z;
                link.y += rise * .5f;
                link.z += run * .5f;
                link.rotation.rotationX((float) -Math.atan2(rise, run));
                link.zScale = (Mth.sqrt(rise * rise + run * run) + JOINT_OVERLAP) / LINK_LENGTH;
            }
        }

        @Override
        public boolean hideForTurretControllerWhileZooming() {
            return true;
        }
    }
}
