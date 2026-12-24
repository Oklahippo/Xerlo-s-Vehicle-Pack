package tech.xvp;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Pose;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

public final class OspreyCabin {
    private final Osprey plane;
    private final List<AABB> boxes = new ArrayList<>();
    private Vec3 origin;
    private float rotation;
    private float progress;

    OspreyCabin(Osprey plane) {
        this.plane = plane;
    }

    public static boolean replacesHull(Entity vehicle, Entity player) {
        if (!(vehicle instanceof Osprey aircraft) || aircraft.cabin == null || !aircraft.parked()) return false;
        Vec3 feet = player.position().subtract(aircraft.position()).yRot(aircraft.getYRot() * Mth.DEG_TO_RAD);
        return Math.abs(feet.x) < 2 && feet.y < 3.4 && feet.z >= -5.8 && feet.z <= 4.22;
    }

    public static List<VoxelShape> collisions(Player player, AABB bounds, List<VoxelShape> original) {
        if (bounds.getSize() > 16) return original;
        List<VoxelShape> result = original;
        for (var plane : player.level().getEntitiesOfClass(Osprey.class, bounds.inflate(6, 1, 6))) {
            if (plane.cabin == null || !plane.parked()) continue;
            for (var box : plane.cabin.geometry()) {
                if (!box.intersects(bounds)) continue;
                if (result == original) result = new ArrayList<>(original);
                result.add(Shapes.create(box));
            }
        }
        return result;
    }

    private List<AABB> geometry() {
        float yaw = plane.getYRot() * Mth.DEG_TO_RAD;
        float open = plane.doorProgress(1);
        if (plane.position().equals(origin) && rotation == yaw && progress == open) return boxes;
        origin = plane.position();
        rotation = yaw;
        progress = open;
        boxes.clear();
        for (int section = 0; section < 24; section++) {
            double rear = -3.2 + section * .31;
            double floor = 1.16 - .058 * rear;
            slab(-1.1, rear, 1.1, rear + .31, 0, floor);
            slab(-1.1, rear, 1.1, rear + .31, floor + 2.13, floor + 2.32);
        }
        slab(1, -3.2, 1.18, 4.24, 0, 3.5);
        slab(-1.18, -3.2, -1, 2.88, 0, 3.5);
        slab(-1.18, 4.17, -1, 4.24, 0, 3.5);
        slab(-1.1, 4.23, 1.1, 4.42, 0, 3.4);
        if (open < .9f) {
            slab(-1.18, 2.88, -1, 4.17, 0, 3.3);
            slab(-1.05, -3.3, 1.05, -3.16, 0, 3.4);
        }
        if (open > 0) {
            double angle = Math.toRadians(19.18 - 46.6 * (1 - open));
            for (int step = 0; step < 12; step++) {
                double distance = step * .2;
                slab(-.96, -3.2 - (distance + .2) * Math.cos(angle), .96,
                        -3.2 - distance * Math.cos(angle), 0, 1.315 - distance * Math.sin(angle));
            }
            for (int step = 0; step < 3; step++) {
                slab(-1.1 - (step + 1) * .29 * open, 3.03, -1.1 - step * .29 * open,
                        4.01, 0, .94 - step * .23 * open);
            }
        }
        return boxes;
    }

    private void slab(double left, double rear, double right, double front, double bottom, double top) {
        boolean across = right - left > front - rear;
        int count = Math.abs(Math.sin(2 * rotation)) < .001 ? 1
                : Mth.ceil(Math.max(right - left, front - rear) / .18);
        double width = (right - left) / (across ? count : 1);
        double depth = (front - rear) / (across ? 1 : count);
        double cosine = Math.abs(Math.cos(rotation));
        double sine = Math.abs(Math.sin(rotation));
        for (int part = 0; part < count; part++) {
            double lateral = left + width * (across ? part + .5 : .5);
            double forward = rear + depth * (across ? .5 : part + .5);
            Vec3 center = new Vec3(lateral, (bottom + top) / 2, forward).yRot(-rotation).add(origin);
            boxes.add(AABB.ofSize(center, cosine * width + sine * depth, top - bottom,
                    sine * width + cosine * depth));
        }
    }

    Vec3 dismount(ServerPlayer player, int index) {
        if (index < 0 || index >= plane.getMaxPassengers()) return null;
        var seat = plane.getSeat(index);
        if (seat == null) return null;
        var dimensions = player.getDimensions(Pose.STANDING);
        var hull = geometry();
        double preferred = seat.getPosition().z;
        double nearest = Double.MAX_VALUE;
        Vec3 result = null;
        for (int row = 0; row < 9; row++) {
            double forward = 3.25 - row * .735;
            double distance = Math.abs(forward - preferred);
            if (distance >= nearest) continue;
            Vec3 base = new Vec3(0, 0, forward).yRot(-rotation).add(origin);
            AABB feet = dimensions.makeBoundingBox(base);
            double floor = origin.y;
            for (var box : hull) {
                if (box.maxY < origin.y + 2 && box.intersects(feet)) floor = Math.max(floor, box.maxY);
            }
            if (floor == origin.y) continue;
            Vec3 spot = base.add(0, floor - origin.y + .001, 0);
            AABB body = dimensions.makeBoundingBox(spot);
            if (hull.stream().anyMatch(body::intersects) || !plane.level().getWorldBorder().isWithinBounds(body)
                    || plane.level().getBlockCollisions(player, body).iterator().hasNext()
                    || !plane.level().getEntities(player, body, other -> other != plane && other.isAlive()
                    && !other.isSpectator() && !plane.hasPassenger(other) && other.isPickable()).isEmpty()) continue;
            result = spot;
            nearest = distance;
        }
        return result;
    }

    boolean occupied() {
        for (var player : plane.level().getEntitiesOfClass(Player.class, plane.getBoundingBox().inflate(6))) {
            if (player.isPassenger() || player.isSpectator()) continue;
            if (plane.doorProgress(1) <= .9f && !inside(player)) continue;
            Vec3 feet = player.position().subtract(plane.position()).yRot(plane.getYRot() * Mth.DEG_TO_RAD);
            if (feet.y < -.2 || feet.y > 3.1) continue;
            if (Math.abs(feet.x) < 1.05 && feet.z > -5.8 && feet.z < 4.23) return true;
            if (feet.x > -2.1 && feet.x < -1 && feet.z > 2.88 && feet.z < 4.17) return true;
        }
        return false;
    }

    boolean inside(Player player) {
        Vec3 feet = player.position().subtract(plane.position()).yRot(plane.getYRot() * Mth.DEG_TO_RAD);
        return Math.abs(feet.x) <= .98 && feet.y >= .8 && feet.y <= 2 && feet.z >= -3.2 && feet.z <= 4.23;
    }

    int target(Player player) {
        if (!plane.parked() || player.isPassenger() || player.isSpectator() || player.isShiftKeyDown()
                || !player.getMainHandItem().isEmpty() || !inside(player)) return -1;
        float yaw = plane.getYRot() * Mth.DEG_TO_RAD;
        Vec3 feet = player.position().subtract(plane.position()).yRot(yaw);
        Vec3 eye = feet.add(0, player.getEyeHeight(), 0);
        Vec3 end = eye.add(player.getLookAngle().yRot(yaw).scale(2.6));
        double nearest = Double.MAX_VALUE;
        int selected = -1;
        for (int index = 0; index < plane.getMaxPassengers(); index++) {
            var seat = plane.getSeat(index);
            if (seat == null) continue;
            Vec3 center = seat.getPosition().add(0, .77, 0);
            var hit = AABB.ofSize(center, .54, .87, .68).clip(eye, end);
            if (hit.isEmpty()) continue;
            double distance = eye.distanceToSqr(hit.get());
            if (distance < nearest) {
                nearest = distance;
                selected = index;
            }
        }
        return selected;
    }

    void board(ServerPlayer player) {
        int seat = target(player);
        if (seat < 0 || plane.getNthEntity(seat) != null) return;
        plane.boardSeat(player, seat);
    }
}
