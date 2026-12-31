package tech.xvp;

import com.atsuishio.superbwarfare.config.server.MiscConfig;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.event.ClientEventHandler;
import com.atsuishio.superbwarfare.init.ModKeyMappings;
import com.atsuishio.superbwarfare.tools.VectorToolKt;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

final class BombSight {
    private static final boolean EXTERNAL_RING = net.neoforged.fml.ModList.get().isLoaded("dragonrise_reforge");
    private static final int GREEN = 0xff94ffbd;
    private static final int AMBER = 0xffffc55a;
    private static final int WHITE = 0xfff3fffa;
    private static final int SHADOW = 0x94031513;
    private static int altitude;
    private static String weapon;
    private static Guidance.Aim aim;
    private static boolean waitForRelease;
    private static int unconfirmed;

    static boolean active(F35B jet) {
        return ClientEventHandler.zoomVehicle && jet.bombSelected();
    }

    static void tick(Minecraft client) {
        var player = client.player;
        if (player == null || !(player.getVehicle() instanceof F35B jet)
                || jet.getSeatIndex(player) != 0 || !jet.bombSelected()) {
            if (aim != null && player != null && player.getVehicle() instanceof F35B aircraft
                    && aim.vehicle() == aircraft.getId()) clear(aircraft);
            waitForRelease = false;
            weapon = null;
            aim = null;
            return;
        }
        String selected = jet.getGunName(0);
        if (!selected.equals(weapon) || aim != null && aim.vehicle() != jet.getId()) {
            if (aim != null) {
                clear(jet);
                waitForRelease = true;
            }
            weapon = selected;
        }
        if (active(jet)) {
            Vec3 origin = jet.position();
            Vec3 below = origin.add(0, -GuidedBomb.RANGE, 0);
            var ground = jet.level().clip(new ClipContext(origin, below, ClipContext.Block.COLLIDER, ClipContext.Fluid.ANY, jet));
            altitude = ground.getType() == HitResult.Type.MISS ? -1 : Math.max(0, (int) (origin.y - ground.getLocation().y));
        }
        if (client.screen != null || !ModKeyMappings.VEHICLE_SEEK.isDown()) {
            if (aim != null) clear(jet);
            waitForRelease = false;
            return;
        }
        if (waitForRelease) return;
        if (aim == null) {
            aim = acquire(client, jet);
            unconfirmed = 0;
            if (aim != null) send(aim);
            return;
        }
        if (aim.target() > 0) {
            Entity vehicle = jet.level().getEntity(aim.target());
            if (!GuidedBomb.groundVehicle(vehicle)) {
                lose(jet);
                return;
            }
            aim = new Guidance.Aim(jet.getId(), vehicle.getId(), vehicle.getBoundingBox().getCenter());
        }
        unconfirmed = jet.confirmed(aim) ? 0 : unconfirmed + 1;
        if (jet.distanceToSqr(aim.point()) > GuidedBomb.RANGE_SQR || unconfirmed > 15) lose(jet);
        else if (player.tickCount % 4 == 0) send(aim);
    }

    private static Guidance.Aim acquire(Minecraft client, F35B jet) {
        var camera = client.gameRenderer.getMainCamera();
        boolean zoom = active(jet);
        Vec3 start = zoom ? camera.getPosition() : jet.getViewPos(client.player, 1);
        if (start == null) return null;
        Vec3 direction = zoom ? new Vec3(camera.getLookVector()) : jet.getViewVector(1);
        Vec3 end = start.add(direction.scale(GuidedBomb.RANGE));
        var block = jet.level().clip(new ClipContext(start, end, ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, jet));
        Vec3 point = block.getLocation();
        if ("SDB2".equals(weapon)) {
            double closest = start.distanceToSqr(point);
            VehicleEntity selected = null;
            for (var candidate : jet.level().getEntitiesOfClass(VehicleEntity.class,
                    new AABB(start, point).inflate(.5), GuidedBomb::groundVehicle)) {
                var hit = candidate.getBoundingBox().inflate(.25).clip(start, point);
                if (hit.isPresent() && start.distanceToSqr(hit.get()) < closest) {
                    closest = start.distanceToSqr(hit.get());
                    selected = candidate;
                }
            }
            if (selected != null) return new Guidance.Aim(jet.getId(), selected.getId(), selected.getBoundingBox().getCenter());
        }
        return block.getType() == HitResult.Type.BLOCK ? new Guidance.Aim(jet.getId(), 0, point) : null;
    }

    private static void lose(F35B jet) {
        clear(jet);
        waitForRelease = true;
    }

    private static void clear(F35B jet) {
        send(new Guidance.Aim(jet.getId(), -1, Vec3.ZERO));
        aim = null;
    }

    private static void send(Guidance.Aim aim) {
        PacketDistributor.sendToServer(aim);
    }

    private static ResourceLocation frame(String name) {
        return ResourceLocation.fromNamespaceAndPath("superbwarfare", "textures/overlay/frame/frame_" + name + ".png");
    }

    private static final ResourceLocation TARGET = frame("target");
    private static final ResourceLocation LOCK = frame("lock");

    static void renderLock(F35B jet, GuiGraphics gui) {
        if (MiscConfig.HIDE_COMBAT_HUD.get() || aim == null || aim.vehicle() != jet.getId()
                || !jet.getGunName(0).equals(weapon)) return;
        Vec3 mark = VectorToolKt.worldToScreen(aim.point());
        if (mark.z <= 0) return;
        gui.blit(jet.confirmed(aim) ? LOCK : TARGET, (int) Math.round(mark.x) - 12,
                (int) Math.round(mark.y) - 12, 0, 0, 24, 24, 24, 24);
    }

    static void render(F35B jet, GuiGraphics gui, float partial) {
        int width = gui.guiWidth(), height = gui.guiHeight();
        int center = width / 2, middle = height / 2;
        float pitch = -jet.getPitch(partial);
        float roll = Mth.wrapDegrees(Mth.rotLerp(partial, jet.getPrevRoll(), jet.getRoll()));
        int ink = pitch <= -40 ? AMBER : GREEN;
        var pose = gui.pose();
        pose.pushPose();
        pose.translate(center, middle, 0);
        pose.mulPose(Axis.ZP.rotationDegrees(roll));
        int offset = (int) (height * .215 * Math.tanh(pitch / 30));
        int span = Math.min(width * 3 / 10, height * 2 / 5);
        for (int sign = -1; sign <= 1; sign += 2) {
            int edge = sign * span;
            horizontal(gui, edge, edge * 7 / 10, offset, ink);
            horizontal(gui, edge * 13 / 20, edge * 2 / 5, offset, ink);
            vertical(gui, edge, offset, offset + 7, ink);
            vertical(gui, edge * 4 / 5, offset, offset + 4, ink);
            vertical(gui, edge * 2 / 5, offset, offset + 4, ink);
        }
        pose.popPose();
        label(gui, "P " + Math.round(pitch) + "°", 29, 15, ink);
        label(gui, "R " + Math.round(roll) + "°", width - 29, 15, GREEN);
        int heading = Math.floorMod(Math.round(jet.getYaw(partial)) + 180, 360);
        label(gui, heading + "°", center, 15, GREEN);
        int spacing = Math.min(10, width / 28);
        for (int tick = -6; tick <= 6; tick++) {
            int column = center + tick * spacing - heading % 5 * spacing / 5;
            gui.vLine(column, 3, (heading / 5 + tick) % 3 == 0 ? 11 : 8, GREEN);
        }
        gui.vLine(center, 8, 14, WHITE);
        tape(gui, 28, middle, 1, "SPD", (int) Math.round(jet.getAbsoluteSpeed() * 72));
        tape(gui, width - 28, middle, -1, "AGL", altitude);
        if (MiscConfig.HIDE_COMBAT_HUD.get()) return;
        horizontal(gui, center - 7, center - 2, middle, GREEN);
        horizontal(gui, center + 2, center + 7, middle, GREEN);
        vertical(gui, center, middle - 8, middle - 1, GREEN);
        vertical(gui, center, middle + 1, middle + 8, GREEN);
        Vec3 impact = ClientEventHandler.bombHitPosO.lerp(ClientEventHandler.bombHitPos, partial);
        Vec3 circle = VectorToolKt.worldToScreen(impact);
        if (!EXTERNAL_RING && circle.z > 0 && !impact.equals(Vec3.ZERO)) {
            int left = (int) Math.round(circle.x), top = (int) Math.round(circle.y);
            for (int row = -5; row <= 5; row++) {
                int radius = (int) Math.round(Math.sqrt(25 - row * row));
                int cap = Math.abs(row) == 5 ? 2 : 0;
                gui.hLine(left - radius - cap, left - radius + cap, top + row, GREEN);
                gui.hLine(left + radius - cap, left + radius + cap, top + row, GREEN);
            }
        }
        String key = jet.getGunName(0);
        String name = "SDB2".equals(key) ? "SDB2" : "JDAM";
        String state = waitForRelease ? "LOST" : "FREE";
        boolean designated = aim != null && aim.vehicle() == jet.getId() && key.equals(weapon);
        if (designated && !jet.confirmed(aim)) {
            state = "WAIT";
        } else if (designated) {
            boolean tracking = aim.target() > 0;
            state = tracking ? "TRK" : "GPS";
            label(gui, Math.round(jet.position().distanceTo(aim.point())) + " m", center, height - 47, WHITE);
        }
        int ammo = jet.getAmmoCount(key);
        boolean opening = "Bomb".equals(key) && ammo > 0 && ammo <= 2 && jet.bayProgress(partial) < 1;
        int color = waitForRelease || "WAIT".equals(state) || ammo == 0 || opening ? AMBER : GREEN;
        label(gui, name + "  " + ammo + "  " + state + (opening ? "  BAY" : ""), center, height - 33, color);
    }

    private static void tape(GuiGraphics gui, int x, int y, int side, String name, int value) {
        int rail = x + side * 18;
        gui.fill(x - 15, y - 8, x + 16, y + 8, SHADOW);
        label(gui, value < 0 ? "---" : Integer.toString(value), x, y - 4, WHITE);
        label(gui, name, x, y + 11, GREEN);
        vertical(gui, rail, y - 40, y + 40, GREEN);
        horizontal(gui, rail - 3 * side, rail + 6 * side, y, WHITE);
        if (value < 0) return;
        for (int tick = -4; tick <= 4; tick++) {
            int unit = value / 10 + tick;
            int row = y - tick * 9 + value % 10 * 9 / 10;
            if (unit >= 0 && Math.abs(row - y) <= 39 && Math.abs(row - y) > 2) {
                gui.hLine(rail, rail + side * (unit % 5 == 0 ? 6 : 3), row, GREEN);
            }
        }
    }

    private static void horizontal(GuiGraphics gui, int from, int to, int row, int color) {
        gui.hLine(from, to, row + 1, SHADOW);
        gui.hLine(from, to, row, color);
    }

    private static void vertical(GuiGraphics gui, int column, int from, int to, int color) {
        gui.vLine(column + 1, from, to, SHADOW);
        gui.vLine(column, from, to, color);
    }

    private static void label(GuiGraphics gui, String value, int center, int top, int color) {
        var font = Minecraft.getInstance().font;
        gui.drawString(font, value, center - font.width(value) / 2, top, color, true);
    }
}
