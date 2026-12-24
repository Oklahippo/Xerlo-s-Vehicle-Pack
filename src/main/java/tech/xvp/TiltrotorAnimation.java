package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.google.gson.Gson;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import net.minecraft.client.Minecraft;
import net.minecraft.util.Mth;

/** Samples exported door and landing gear tracks independently of the flight controls. */
final class TiltrotorAnimation {
    private record Track(String bone, boolean gear, boolean rotate, float[][] frames) {}
    private static final Track[] VALOR = load("mv_75a");
    private static final Track[] OSPREY = load("v_22");

    private static Track[] load(String name) {
        try (var stream = TiltrotorAnimation.class.getResourceAsStream("/assets/xvp/poses/" + name + ".json");
             var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            return new Gson().fromJson(reader, Track[].class);
        } catch (IOException ex) {
            throw new UncheckedIOException(ex);
        }
    }

    private static void rotate(VehicleModelInstance model, String name, float pitch, float yaw, float roll) {
        var bone = model.getBone(name);
        if (bone != null) bone.rotation.rotateZYX(roll * Mth.DEG_TO_RAD, yaw * Mth.DEG_TO_RAD, pitch * Mth.DEG_TO_RAD);
    }

    static void tracks(VehicleModelInstance model, boolean valor, float gear, float open) {
        float orientation = valor ? -1 : 1;
        for (Track track : valor ? VALOR : OSPREY) {
            float time = track.gear() ? gear : open;
            float[][] frames = track.frames();
            int end = 1;
            while (end < frames.length - 1 && frames[end][0] < time) end++;
            float[] start = frames[end - 1], finish = frames[end];
            float weight = Mth.clamp((time - start[0]) / (finish[0] - start[0]), 0, 1);
            float lateral = orientation * Mth.lerp(weight, start[1], finish[1]);
            float vertical = Mth.lerp(weight, start[2], finish[2]);
            float depth = orientation * Mth.lerp(weight, start[3], finish[3]);
            if (track.rotate()) {
                rotate(model, track.bone(), lateral, vertical, depth);
            } else {
                var bone = model.getBone(track.bone());
                if (bone == null) continue;
                bone.x += lateral;
                bone.y += vertical;
                bone.z += depth;
            }
        }
    }

    static void apply(Mv75 vehicle, VehicleModelInstance model, float partial, float open) {
        float tilt = vehicle.blend(partial);
        tracks(model, true, tilt, open);
        var client = Minecraft.getInstance();
        boolean exterior = client.player == null || client.player.getVehicle() != vehicle
                || !client.options.getCameraType().isFirstPerson();
        float spin = Mth.lerp(partial, vehicle.getPropellerRotO(), vehicle.getPropellerRot());
        float left = Mth.lerp(partial, vehicle.getFlap1LRotO(), vehicle.getFlap1LRot());
        float right = Mth.lerp(partial, vehicle.getFlap1RRotO(), vehicle.getFlap1RRot());
        float pitch = Mth.lerp(partial, vehicle.getFlap2LRotO(), vehicle.getFlap2LRot());
        float yaw = Mth.lerp(partial, vehicle.getFlap3RotO(), vehicle.getFlap3Rot()) / 5;
        rotate(model, "move_cluster", 0, 0, vehicle.barrelAngle(partial));
        for (int sign : new int[]{1, -1}) {
            String side = sign > 0 ? "L" : "R";
            rotate(model, "move_Tilt_" + side, -90 * tilt, 0, 0);
            rotate(model, "move_Rotor_" + side, 0, -sign * spin * 0.32f * Mth.RAD_TO_DEG, 0);
            rotate(model, "move_Flap_" + side, 37 * (1 - tilt) + tilt * (left + right) / 2, 0, 0);
            rotate(model, "move_Aileron_" + side, tilt * sign * (left - right) / 2, 0, 0);
            float tail = tilt * (pitch + sign * yaw);
            rotate(model, "move_Ruddervator_" + side, 0.54f * tail, -sign * 0.7f * tail, -sign * 0.49f * tail);
            for (String glass : new String[]{"Windshield_" + side, "Skylight_" + side,
                    "Pilot_glass_" + side, "Door_glass_" + side + "1"}) {
                var pane = model.getBone("move_" + glass);
                if (pane != null) pane.visible = exterior;
            }
        }
    }
}
