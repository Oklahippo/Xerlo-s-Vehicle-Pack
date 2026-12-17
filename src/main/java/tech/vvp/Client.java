package tech.vvp;
import com.atsuishio.superbwarfare.client.renderer.entity.BasicVehicleRenderer;
import com.atsuishio.superbwarfare.client.renderer.entity.Mi28Renderer;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
@EventBusSubscriber(modid="triad",value=Dist.CLIENT,bus=EventBusSubscriber.Bus.MOD)
public final class Client {
 @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers e){
  e.registerEntityRenderer(VvpMod.M.get(),Mi28Renderer::new);
  e.registerEntityRenderer(VvpMod.B.get(),c->new Tracks(c,false));
  e.registerEntityRenderer(VvpMod.K.get(),c->new Tracks(c,true));
 }
 static final class Tracks extends BasicVehicleRenderer {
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
