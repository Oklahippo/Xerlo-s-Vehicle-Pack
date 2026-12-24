package tech.xvp.mixin;

import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import com.atsuishio.superbwarfare.entity.vehicle.utils.VehicleEngineUtils;
import net.minecraft.util.Mth;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import tech.xvp.Osprey;

@Mixin(value = VehicleEngineUtils.class, remap = false)
public abstract class BankRecoveryMixin {
    @Unique
    private static final String XVP_BANK = "Lcom/atsuishio/superbwarfare/entity/vehicle/base/VehicleEntity;setZRot(F)V";

    @Redirect(method = "helicopterEngine", at = @At(value = "INVOKE", target = XVP_BANK, ordinal = 0))
    private static void xvp$rotorRecovery(VehicleEntity vehicle, float leveled) {
        xvp$applyRecovery(vehicle, leveled);
    }

    @Redirect(method = "aircraftEngine", at = @At(value = "INVOKE", target = XVP_BANK, ordinal = 1))
    private static void xvp$positiveRecovery(VehicleEntity vehicle, float leveled) {
        xvp$applyRecovery(vehicle, leveled);
    }

    @Redirect(method = "aircraftEngine", at = @At(value = "INVOKE", target = XVP_BANK, ordinal = 2))
    private static void xvp$negativeRecovery(VehicleEntity vehicle, float leveled) {
        xvp$applyRecovery(vehicle, leveled);
    }

    @Unique
    private static void xvp$applyRecovery(VehicleEntity vehicle, float leveled) {
        if (vehicle instanceof Osprey) {
            float bank = vehicle.getRoll();
            float distance = 180f - Math.abs(Mth.wrapDegrees(bank));
            if (distance < 45f) {
                float weight = Mth.sin(distance * Mth.DEG_TO_RAD * 2);
                leveled = Mth.lerp(weight, bank, leveled);
            }
        }
        vehicle.setZRot(leveled);
    }
}
