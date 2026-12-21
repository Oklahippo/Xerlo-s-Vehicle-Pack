// SPDX-License-Identifier: GPL-3.0-only
package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.client.overlay.VehicleMainWeaponHudOverlay;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.event.ClientEventHandler;
import com.atsuishio.superbwarfare.tools.SeekTool;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.client.renderer.projectile.BasicProjectileRenderer;
import net.minecraft.resources.ResourceLocation;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.util.Mth;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod.EventBusSubscriber;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RenderPlayerEvent;
import org.lwjgl.glfw.GLFW;

import java.util.Comparator;
import java.util.List;

/** Keeps renderer registration and all Minecraft client types on the physical client. */
@EventBusSubscriber(modid = XvpMod.ID, value = Dist.CLIENT)
public final class Client {
    private Client() {}

    @SubscribeEvent
    public static void fitPantherCrew(RenderPlayerEvent.Pre event) {
        var player = event.getEntity();
        if (!(player.getVehicle() instanceof Kf51 vehicle)) return;
        float scale = vehicle.getSeatIndex(player) == 0 ? 0.69f : 0.76f;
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
            var atlas = new ResourceLocation(XvpMod.ID, "textures/bedrock/vehicle/zbd_100.png");
            event.registerEntityRenderer(XvpMod.LOITERING.get(), ctx -> new BasicProjectileRenderer<LoiteringMunition>(ctx) {
                @Override public ResourceLocation getTextureLocation(LoiteringMunition entity) { return atlas; }
            });
            event.registerEntityRenderer(XvpMod.DRONE.get(), ctx -> new BasicProjectileRenderer<HeavyDrone>(ctx) {
                @Override public ResourceLocation getTextureLocation(HeavyDrone entity) { return atlas; }
            });
            event.registerEntityRenderer(XvpMod.RAH_66.get(), Moving::new);
            event.registerEntityRenderer(XvpMod.COMANCHE_BEAST.get(), Moving::new);
            event.registerEntityRenderer(XvpMod.MI_35M.get(), Moving::new);
            event.registerEntityRenderer(XvpMod.BORSUK.get(), ctx -> new Tracks(ctx, Tracks.BORSUK));
            event.registerEntityRenderer(XvpMod.KURGANETS.get(), ctx -> new Tracks(ctx, Tracks.KURGANETS));
        }
    }

    /** Adds door and store animations after SBW applies its turret and recoil transforms. */
    private static class Moving extends BasicVehicleRenderer {
        private static final String[] PANES = {
            "pane_glass_front", "pane_glass_rear", "pane_nose_hatch", "pane_pilot_hatch",
            "pane_hull", "pane_door_upper_port", "pane_door_upper_starboard"
        };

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
            if (!(entity instanceof XvpVehicle vehicle)) {
                return;
            }
            float open = vehicle.doorProgress(partialTick);
            if (vehicle instanceof Kf51 panther) {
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
            } else if (vehicle instanceof Comanche comanche) {
                animateComanche(comanche, model, partialTick, open);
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
        }

        private static void animateComanche(Comanche vehicle, VehicleModelInstance model,
                                            float partialTick, float open) {
            ComancheAnimation.apply(vehicle, model, partialTick, open);
            float rotor = Mth.lerp(partialTick, vehicle.getPropellerRotO(), vehicle.getPropellerRot());
            if (!vehicle.isWreck()) {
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
            if (!vehicle.isWreck()) {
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
