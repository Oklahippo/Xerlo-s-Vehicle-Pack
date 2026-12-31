// SPDX-License-Identifier: GPL-3.0-only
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
    static final Wing[] WINGS = {new Wing("L", -1), new Wing("R", 1)};

    /** Each aircraft family has its own case-sensitive bone names. Right is positive on the Osprey. */
    static final class Wing {
        final int sign;
        final String hatch, nacelle, rotor, inner, outer, rudder;
        final String tilt, propeller, flap, aileron, tail;
        final String[] panes;

        Wing(String side, int sign) {
            this.sign = sign;
            hatch = "move_idws_hatch_" + side;
            nacelle = "move_nacelle_" + side;
            rotor = "move_rotor_" + side;
            inner = "move_flaperon_in_" + side;
            outer = "move_flaperon_out_" + side;
            rudder = "move_rudder_" + side;
            tilt = "move_Tilt_" + side;
            propeller = "move_Rotor_" + side;
            flap = "move_Flap_" + side;
            aileron = "move_Aileron_" + side;
            tail = "move_Ruddervator_" + side;
            panes = new String[]{"move_Windshield_" + side, "move_Skylight_" + side,
                    "move_Pilot_glass_" + side, "move_Door_glass_" + side + "1"};
        }
    }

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
            var bone = VehicleMotion.visualPart(model, track.bone());
            if (bone == null) continue;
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
                bone.rotation.rotateZYX(depth * Mth.DEG_TO_RAD, vertical * Mth.DEG_TO_RAD, lateral * Mth.DEG_TO_RAD);
            } else {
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
        rotate(model, "move_cluster", 0, 0, vehicle.cannonSpin(partial));
        for (Wing wing : WINGS) {
            int sign = -wing.sign;
            rotate(model, wing.tilt, -90 * tilt, 0, 0);
            rotate(model, wing.propeller, 0, -sign * spin * 0.32f * Mth.RAD_TO_DEG, 0);
            rotate(model, wing.flap, 37 * (1 - tilt) + tilt * (left + right) / 2, 0, 0);
            rotate(model, wing.aileron, tilt * sign * (left - right) / 2, 0, 0);
            float tail = tilt * (pitch + sign * yaw);
            rotate(model, wing.tail, 0.54f * tail, -sign * 0.7f * tail, -sign * 0.49f * tail);
            for (String glass : wing.panes) {
                var pane = model.getBone(glass);
                if (pane != null) pane.visible = exterior;
            }
        }
    }
}
