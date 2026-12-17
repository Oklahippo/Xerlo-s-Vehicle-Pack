package tech.vvp;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.client.model.entity.VehicleModelInstance;
import com.atsuishio.superbwarfare.entity.vehicle.base.VehicleEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.util.Mth;
import com.mojang.blaze3d.vertex.PoseStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
@EventBusSubscriber(modid="triad",value=Dist.CLIENT,bus=EventBusSubscriber.Bus.MOD)
public final class Client {
 @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers e){
  e.registerEntityRenderer(VvpMod.M.get(),Moving::new);
  e.registerEntityRenderer(VvpMod.B.get(),c->new Tracks(c,false));
  e.registerEntityRenderer(VvpMod.K.get(),c->new Tracks(c,true));
 }
 static class Moving extends BasicVehicleRenderer {
  Moving(EntityRendererProvider.Context c){super(c);}
  void rotate(VehicleModelInstance model,String name,float x,float y,float z){
   var b=model.getBone("move_"+name);
   if(b!=null)b.rotation.rotateXYZ(x*Mth.DEG_TO_RAD,y*Mth.DEG_TO_RAD,z*Mth.DEG_TO_RAD);
  }
  void show(VehicleModelInstance model,String name,boolean enabled){
   var b=model.getBone("move_"+name);
   if(b!=null)b.visible=enabled;
  }
  @Override public void transformCustomModelPart(VehicleEntity entity,VehicleModelInstance model,PoseStack stack,float yaw,float t){
   super.transformCustomModelPart(entity,model,stack,yaw,t);
   if(!(entity instanceof TriadVehicle v))return;
   boolean heli=v.getType()==VvpMod.M.get(),k=v.getType()==VvpMod.K.get();
   int ammo=v.getAmmoCount(heli?"DriverMissile":"Missile");
   for(int i=0;i<(heli?8:k?4:2);i++)show(model,"round"+i,i<ammo);
   float f=Mth.lerp(t,v.previousDoors,v.doors)/30;
   float a=f*f*(3-2*f);
   if(heli){
    float rot=Mth.lerp(t,v.getPropellerRotO(),v.getPropellerRot());
    if(!v.isWreck()){
     var rotor=model.getBone("move_propeller");if(rotor!=null)rotor.rotation.rotateY(rot);
     var tail=model.getBone("move_tailPropeller");if(tail!=null)tail.rotation.rotateX(6*rot);
    }
    int rockets=v.getAmmoCount("Rocket");
    for(int i=0;i<40;i++)show(model,"rocket"+i,i<rockets);
    var mc=Minecraft.getInstance();
    boolean outside=mc.player==null || mc.player.getVehicle()!=v || !mc.options.getCameraType().isFirstPerson();
    for(String key:new String[]{"glass_front","glass_rear","nose_hatch","pilot_hatch"})show(model,"pane_"+key,outside);
    rotate(model,"door_upper_port",0,0,-103*a);
    rotate(model,"door_lower_port",0,0,125*a);
    rotate(model,"door_upper_starboard",0,0,103*a);
    rotate(model,"door_lower_starboard",0,0,-125*a);
    rotate(model,"nose_hatch",0,0,66*a);
    rotate(model,"pilot_hatch",0,-65*a,0);
   }else if(k){
    rotate(model,"rear_ramp",110*a,0,0);
    rotate(model,"rear_door",0,-94*a,0);
    rotate(model,"driver_hatch",0,0,-88*a);
    rotate(model,"commander_hatch",0,0,88*a);
    rotate(model,"roof_hatch",86*a,0,0);
   }else{
    rotate(model,"ramp",123*a,0,0);
    rotate(model,"driver_lid",95*a,0,0);
   }
  }
 }
 static final class Tracks extends Moving {
  final double[][] path;
  final double[] offsets;
  Tracks(EntityRendererProvider.Context c,boolean k){
   super(c);
   // Track coordinates relative to the top-front pivot, in Bedrock units.
   path=k?new double[][]{{0,0},{0,90},{-1,93},{-3,95},{-6,96},{-9,95},{-16,85},{-18.2,80},{-18.2,11},{-17,8},{-10,-3},{-6,-5},{-3,-4},{-1,-2},{0,0}}:
    new double[][]{{0,0},{0,90},{-1,93},{-3,95},{-6,96},{-9,95},{-15,82},{-17,78},{-17,14},{-16,10},{-10,-3},{-6,-5},{-3,-4},{-1,-2},{0,0}};
   offsets=new double[path.length];
   for(int i=1;i<path.length;i++)offsets[i]=offsets[i-1]+Math.hypot(path[i][0]-path[i-1][0],path[i][1]-path[i-1][1]);
  }
  float at(float t,int axis){
   double s=t*offsets[path.length-1]/100;
   int i=0;while(i<path.length-2 && offsets[i+1]<s)i++;
   double[] a=path[i],b=path[i+1];
   if(axis==2)return (float)Math.toDegrees(Math.atan2(b[0]-a[0],b[1]-a[1]));
   return (float)(a[axis]+(b[axis]-a[axis])*(s-offsets[i])/(offsets[i+1]-offsets[i]));
  }
  public float getTrackDistance(){return 1f;}
  public float getBoneMoveY(float t){return at(t,0);}
  public float getBoneMoveZ(float t){return at(t,1);}
  public float getBoneRotX(float t){return at(t,2);}
  public boolean hideForTurretControllerWhileZooming(){return true;}
 }
}
