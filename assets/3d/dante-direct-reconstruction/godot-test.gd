extends SceneTree
func _initialize():
 call_deferred("run")
func find_type(n:Node, target:String):
 if n.is_class(target):
  return n
 for c in n.get_children():
  var r = find_type(c,target)
  if r != null:
   return r
 return null
func run():
 for lod in ["close", "standard"]:
  var res = load("res://Dante-Direct-" + lod + ".glb")
  if res == null:
   push_error("GLB import failed");quit(1);return
  var inst = res.instantiate()
  root.add_child(inst)
  var sk = find_type(inst,"Skeleton3D") as Skeleton3D
  var ap = find_type(inst,"AnimationPlayer") as AnimationPlayer
  if sk == null or ap == null or sk.get_bone_count() != 7:
   push_error("Skeleton or anim missing");quit(1);return
  var clips = ap.get_animation_list()
  if clips.size() != 3:
   push_error("Expected three actual clips: " + str(clips));quit(1);return
  var idx=sk.find_bone("Tail.Base")
  ap.play("Happy_Tail_Wag")
  ap.seek(0.0,true);ap.advance(0)
  var a=sk.get_bone_pose_rotation(idx)
  ap.seek(.20,true);ap.advance(0)
  var b=sk.get_bone_pose_rotation(idx)
  if a.angle_to(b) < .01:
   push_error("No actual bone motion");quit(1);return
  print(lod,": ",clips," tail actual quaternion angle ",a.angle_to(b))
  inst.queue_free()
 quit(0)
