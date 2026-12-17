package tech.vvp;
import com.atsuishio.superbwarfare.api.event.RegisterContainersEvent;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.*;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.registries.*;
@Mod("triad")
public final class VvpMod {
 static final DeferredRegister<EntityType<?>> TYPES=DeferredRegister.create(Registries.ENTITY_TYPE,"triad");
 static DeferredHolder<EntityType<?>,EntityType<VehicleEntity>> add(String name,float width,float height){
  return TYPES.register(name,()->EntityType.Builder.<VehicleEntity>of(TriadVehicle::new,MobCategory.MISC).sized(width,height).setTrackingRange(512).setUpdateInterval(1).fireImmune().build("triad:"+name));
 }
 static final DeferredHolder<EntityType<?>,EntityType<VehicleEntity>> K=add("kurganets_25",3.9f,2.1f), B=add("borsuk",3.4f,2.13f), M=add("mi_35m",3.3f,3.8f);
 public VvpMod(IEventBus bus){
  TYPES.register(bus);
  bus.addListener((net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent event)->event.enqueueWork(()->{
   RegisterContainersEvent containers=new RegisterContainersEvent();
   containers.add(K);
   containers.add(B);
   containers.add(M);
  }));
 }
}

