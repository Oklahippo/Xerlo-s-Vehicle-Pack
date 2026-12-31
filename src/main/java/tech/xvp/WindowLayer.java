package tech.xvp;

import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexFormat;
import java.util.function.Function;
import net.minecraft.Util;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;

final class WindowLayer extends RenderType {
    private static final Function<ResourceLocation, WindowLayer> LAYERS =
            Util.memoize(texture -> new WindowLayer(RenderType.entityTranslucent(texture)));

    private WindowLayer(RenderType glass) {
        super("xvp_window_mesh", DefaultVertexFormat.NEW_ENTITY, VertexFormat.Mode.TRIANGLES,
                1024, false, false, glass::setupRenderState, glass::clearRenderState);
    }

    static void draw(VehicleModelInstance model, PoseStack stack, MultiBufferSource buffer,
                     int light, ResourceLocation texture, String name) {
        var window = model.getBone(name);
        if (window == null) return;
        window.visible = true;
        try {
            model.renderSingleBonePass(stack, model.getIndex(name), buffer.getBuffer(LAYERS.apply(texture)),
                    light, OverlayTexture.NO_OVERLAY, 1, 1, 1, 1, false, false);
        } finally {
            window.visible = false;
        }
    }
}
