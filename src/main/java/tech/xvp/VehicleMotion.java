package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.baked.BakedBoneDefinition;
import com.github.mcmodderanchor.simplebedrockmodel.v2.common.model.runtime.BoneState;
import com.google.gson.Gson;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.stream.Collectors;
import net.minecraft.util.Mth;

final class VehicleMotion {
    /** Skip interpolation for empty visual subtrees. Keep models with external locators intact. */
    static BoneState visualPart(VehicleModelInstance model, String name) {
        var part = model.getBone(name);
        if (part != null && part.definition() instanceof BakedBoneDefinition bone
                && !bone.hasQuadsInTree() && !bone.hasVerticesInTree()
                && model.baseModel().locators().length == 0) return null;
        return part;
    }

    private record Track(String action, String bone, String channel, float[][] frames) {
        void apply(VehicleModelInstance model, float phase) {
            var state = visualPart(model, bone);
            if (state == null) return;
            int index = 1;
            while (index < frames.length - 1 && frames[index][0] < phase) index++;
            float[] start = frames[index - 1], end = frames[index];
            float weight = Mth.clamp((phase - start[0]) / (end[0] - start[0]), 0, 1);
            float lateral = Mth.lerp(weight, start[1], end[1]);
            float vertical = Mth.lerp(weight, start[2], end[2]);
            float depth = Mth.lerp(weight, start[3], end[3]);
            switch (channel) {
                case "rotation" -> state.rotation.rotateZYX(depth * Mth.DEG_TO_RAD,
                        vertical * Mth.DEG_TO_RAD, lateral * Mth.DEG_TO_RAD);
                case "position" -> {
                    state.x += lateral;
                    state.y += vertical;
                    state.z += depth;
                }
                case "scale" -> {
                    state.xScale *= lateral;
                    state.yScale *= vertical;
                    state.zScale *= depth;
                }
            }
        }
    }

    static final VehicleMotion LIGHTNING = new VehicleMotion("f_35b");
    static final VehicleMotion LASER = new VehicleMotion("ly_1");
    static final VehicleMotion ABRAMS = new VehicleMotion("m1e3");
    private final Map<String, List<Track>> actions;

    private VehicleMotion(String name) {
        actions = Arrays.stream(readPose(name, Track[].class)).collect(Collectors.groupingBy(Track::action));
    }

    static <T> T readPose(String name, Class<T> type) {
        String path = "/assets/xvp/poses/" + name + ".json";
        try (var stream = Objects.requireNonNull(VehicleMotion.class.getResourceAsStream(path), path);
             var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            return new Gson().fromJson(reader, type);
        } catch (IOException ex) {
            throw new UncheckedIOException(ex);
        }
    }

    void play(VehicleModelInstance model, String action, float phase) {
        for (Track track : actions.get(action)) track.apply(model, phase);
    }
}
