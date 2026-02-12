#This code must be run in Fusion360 to generate a double spiral body according to the parameters set on Line 102

import adsk.core, adsk.fusion, adsk.cam, traceback, math

def adjacent_rectangle(p1, p2, p3):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = app.activeProduct
        rootComp = design.rootComponent

        # Create sketch on XY plane
        sketches = rootComp.sketches
        xyPlane = rootComp.xYConstructionPlane
        sketch = sketches.add(xyPlane)
        

        # Calculate the fourth point: p4 = p2 + (p3 - p1)
        vec_p3_p1 = adsk.core.Vector3D.create(p3.x - p1.x, p3.y - p1.y, p3.z - p1.z)
        p4 = adsk.core.Point3D.create(p2.x + vec_p3_p1.x, p2.y + vec_p3_p1.y, p2.z + vec_p3_p1.z)

        lines = sketch.sketchCurves.sketchLines

        # Draw the four edges of the rectangle
        lines.addByTwoPoints(p1, p2)
        lines.addByTwoPoints(p2, p4)
        lines.addByTwoPoints(p4, p3)
        lines.addByTwoPoints(p3, p1)


    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))

def create_p3(p1, p2, width=5):
    vec_p1_p2 = adsk.core.Vector3D.create(p2.x - p1.x, p2.y - p1.y, 0)
    perp_vec = adsk.core.Vector3D.create(-vec_p1_p2.y, vec_p1_p2.x, 0)
    perp_vec.normalize()
    perp_vec.scaleBy(width)
    p3 = adsk.core.Point3D.create(p1.x + perp_vec.x, p1.y + perp_vec.y, p1.z + perp_vec.z)
    return p3

def circular_pattern(sketch, spline, teethNumber=2):
    if not sketch or not spline or teethNumber < 2:
        raise ValueError("Sketch and spline must be provided. teethNumber must be ≥ 2.")

    import math
    rotated_splines = []

    entities = adsk.core.ObjectCollection.create()
    entities.add(spline)

    # Rotation setup
    normal = sketch.xDirection.crossProduct(sketch.yDirection)
    normal.transformBy(sketch.transform)
    origin = sketch.origin
    origin.transformBy(sketch.transform)

    step = 2 * math.pi / teethNumber
    rotationMatrix = adsk.core.Matrix3D.create()

    for i in range(1, teethNumber):  # start at 1 to skip original
        rotationMatrix.setToRotation(step * i, normal, origin)
        newEntities = sketch.copy(entities, rotationMatrix)

        # Find the rotated spline
        rotatedSpline = None
        for j in range(newEntities.count):
            ent = newEntities.item(j)
            if isinstance(ent, adsk.fusion.SketchFittedSpline):
                rotatedSpline = ent
                break

        if not rotatedSpline:
            raise RuntimeError("No SketchFittedSpline found in copied entities.")

        controlPoints = list(rotatedSpline.geometry.controlPoints)
        rotated_splines.append(controlPoints)

    return rotated_splines


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = app.activeProduct
        rootComp = design.rootComponent

        # Create sketch on XY plane
        sketches = rootComp.sketches
        xyPlane = rootComp.xYConstructionPlane
        sketch = sketches.add(xyPlane)

        # Create point collections
        outerPoints = adsk.core.ObjectCollection.create()
        innerPoints = adsk.core.ObjectCollection.create()

        # Parameters
        k = 0.20
        dr = 0.50
        theta = 25
        
        
        startRange = 0
        endRange = theta * math.pi / 10
        r_0 = 3.0
        splinePoints = 100
        body_extrusion = 6 #unit is cm

        for i in range(splinePoints + 1):
            t = startRange + ((endRange - startRange) / splinePoints) * i

            # Outer spiral
            x_out = r_0 * math.exp(-k * t) * math.cos(t)
            y_out = r_0 * math.exp(-k * t) * math.sin(t)
            outerPoints.add(adsk.core.Point3D.create(x_out, y_out, 0))

            # Inner spiral
            x_in = (r_0 - dr) * math.exp(-k * t) * math.cos(t)
            y_in = (r_0 - dr) * math.exp(-k * t) * math.sin(t)
            innerPoints.add(adsk.core.Point3D.create(x_in, y_in, 0))

        # Create spline curves
        outerSpline = sketch.sketchCurves.sketchFittedSplines.add(outerPoints)
        innerSpline = sketch.sketchCurves.sketchFittedSplines.add(innerPoints)
        
        rotated_outer_spline = circular_pattern(sketch, outerSpline)
        rotated_inner_spline = circular_pattern(sketch, innerSpline)
        
        lines = sketch.sketchCurves.sketchLines
        lines.addByTwoPoints(innerPoints[0], outerPoints[0])
        lines.addByTwoPoints(rotated_inner_spline[0][0], rotated_outer_spline[0][0])
        lines.addByTwoPoints(innerPoints[-1], outerPoints[-1])
        lines.addByTwoPoints(rotated_inner_spline[0][-1], rotated_outer_spline[0][-1])

		#rectangles
        pr_1 = innerPoints[0]     # First corner
        pr_2 = outerPoints[0]    # Adjacent corner along one edge
        pr_3 = adsk.core.Point3D.create(pr_1.x, 3, 0)      # Adjacent corner along other edge
        
        adjacent_rectangle(pr_1,pr_2, adsk.core.Point3D.create(pr_1.x, 3, 0))
        adjacent_rectangle(pr_1,pr_2, adsk.core.Point3D.create(pr_1.x, -3, 0))
        
        pl_1 = rotated_inner_spline[0][0]     # First corner
        pl_2 = rotated_outer_spline[0][0]    # Adjacent corner along one edge
        pl_3 = adsk.core.Point3D.create(pl_1.x, 3, 0)      # Adjacent corner along other edge
        
        adjacent_rectangle(pl_1,pl_2, adsk.core.Point3D.create(pl_1.x, 3, 0))
        adjacent_rectangle(pl_1,pl_2, adsk.core.Point3D.create(pl_1.x, -3, 0))
        
        m_1 = outerPoints[-1]
        m_2 = rotated_outer_spline[0][-1]
        m_3 = adsk.core.Point3D.create(pr_1.x, 0.25, 0)      # Adjacent corner along other edge
        adjacent_rectangle(m_1,m_2, create_p3(m_1, m_2, 0.25))
        adjacent_rectangle(m_1,m_2, create_p3(m_1, m_2, -0.25))
        
        extrudes = rootComp.features.extrudeFeatures
        combineFeatures = rootComp.features.combineFeatures
        extrude_distance = adsk.core.ValueInput.createByReal(body_extrusion)  # 2 units extrusion, change as needed
        new_bodies = []
        for sk in rootComp.sketches:
             for profile in sk.profiles:
                extInput = extrudes.createInput(profile, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
                extInput.setDistanceExtent(False, extrude_distance)
                extrude = extrudes.add(extInput)
                new_body = extrude.bodies.item(0)  # The new body created by extrusion
                new_bodies.append(new_body)

        if len(new_bodies) > 1:
            target_body =new_bodies[0]
            tool_bodies = adsk.core.ObjectCollection.create()
            for body in new_bodies[1:]:
                tool_bodies.add(body)

            combineInput = combineFeatures.createInput(target_body, tool_bodies)
            combineInput.opertaion = adsk.fusion.FeatureOperations.JoinFeatureOperation
            combineFeatures.add(combineInput)

        # #add material
        # lib_name = "Favorites Library"
        # material_lib = app.materialLibraries.itemByName(lib_name)
    
        # material = material_lib.materials.item(0)       #item 0 is Polylite PLA Pro
        # new_bodies[0].material = material

        new_k = int(k * 100)
        new_r = round(dr * 10,1)
        new_name = str(new_r) + "_" + str(theta)

        doc = app.activeDocument
        
        # Get the current cloud folder where the document is stored
        dataFile = doc.dataFile
        if not dataFile:
            ui.messageBox("This document has not been saved to the cloud yet.")
            return

        current_folder = dataFile.parentFolder

        # Save with a new name in the same cloud folder
        description = "Saved via API"
        tag = ""

        doc.saveAs(new_name, current_folder, description, tag)
        # ui.messageBox(f"Successfully saved as '{new_name}' in cloud folder '{current_folder.name}'.")



    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))
