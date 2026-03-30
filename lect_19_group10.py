#!/usr/bin/env python3

import rclpy
import time
from rclpy.node import Node
from rclpy.action import ActionClient

from moveit_msgs.action import MoveGroup
from moveit_msgs.msg import Constraints, PositionConstraint, OrientationConstraint
from geometry_msgs.msg import PoseStamped
from shape_msgs.msg import SolidPrimitive


class MyCobotMoveClient(Node):

    def __init__(self):
        super().__init__('mycobot_move_client')
        
        self.current_pose = 1

        # Create action client for MoveIt MoveGroup
        self._action_client = ActionClient(
            self,
            MoveGroup,
            'move_action'
        )

        self.get_logger().info("Connecting to MoveGroup action server...")
        self._action_client.wait_for_server()
        self.get_logger().info("Connected to MoveGroup action server.")

        # Send motion goal
        self.send_goal()

    def send_goal(self):
        goal_msg = MoveGroup.Goal()

        # Planning settings
        goal_msg.request.group_name = "arm_group"
        goal_msg.request.pipeline_id = "ompl"
        goal_msg.request.allowed_planning_time = 5.0
        
        # Speed scaling factors
        goal_msg.request.max_velocity_scaling_factor = 0.1      
        goal_msg.request.max_acceleration_scaling_factor = 0.1 

        # Define Target Pose
        pose = PoseStamped()
        pose.header.frame_id = "g_base"

        if self.current_pose == 1:
            self.get_logger().info("Moving to Pose 1...")
            pose.pose.position.x = 0.2
            pose.pose.position.y = 0.0
            pose.pose.position.z = 0.2
        else:
            self.get_logger().info("Moving to Pose 2...")
            pose.pose.position.x = 0.2
            pose.pose.position.y = 0.1  
            pose.pose.position.z = 0.2

        pose.pose.orientation.x = 0.0
        pose.pose.orientation.y = 0.0
        pose.pose.orientation.z = 0.0
        pose.pose.orientation.w = 1.0

        # Define Position Constraint
        primitive = SolidPrimitive()
        primitive.type = SolidPrimitive.BOX
        primitive.dimensions = [0.01, 0.01, 0.01]

        position_constraint = PositionConstraint()
        position_constraint.header = pose.header
        position_constraint.link_name = "joint6_flange"
        position_constraint.constraint_region.primitives.append(primitive)
        position_constraint.constraint_region.primitive_poses.append(pose.pose)
        position_constraint.weight = 1.0

        # Define Orientation Constraint
        orientation_constraint = OrientationConstraint()
        orientation_constraint.header = pose.header
        orientation_constraint.link_name = "joint6_flange"
        orientation_constraint.orientation = pose.pose.orientation
        orientation_constraint.absolute_x_axis_tolerance = 0.1
        orientation_constraint.absolute_y_axis_tolerance = 0.1
        orientation_constraint.absolute_z_axis_tolerance = 0.1
        orientation_constraint.weight = 1.0

        # Combine Constraints
        constraints = Constraints()
        constraints.position_constraints.append(position_constraint)
        constraints.orientation_constraints.append(orientation_constraint)

        goal_msg.request.goal_constraints.append(constraints)

        # Send goal asynchronously
        self._action_client.send_goal_async(
            goal_msg,
            feedback_callback=None
        ).add_done_callback(self.goal_response_cb)

    def goal_response_cb(self, future):
        goal_handle = future.result()

        if not goal_handle.accepted:
            self.get_logger().error("Goal rejected.")
            rclpy.shutdown()
            return

        self.get_logger().info("Goal accepted. Waiting for result...")
        goal_handle.get_result_async().add_done_callback(self.result_cb)

    def result_cb(self, future):
        result = future.result().result

        if result.error_code.val == result.error_code.SUCCESS:
            self.get_logger().info("Motion plan and execution successful.")
            
            if self.current_pose == 1:
                print("\n=============================================")
                print("---> FIRST POSE REACHED! TAKE SCREENSHOT! <---")
                print("=============================================\n")
                
                time.sleep(5.0) 
                
                self.current_pose = 2
                self.send_goal()
            else:
                print("\n=============================================")
                print("---> SECOND POSE REACHED! TAKE SCREENSHOT! <---")
                print("=============================================\n")
                
                rclpy.shutdown()

        else:
            self.get_logger().error(f"Motion failed with code: {result.error_code.val}")
            rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)
    node = MyCobotMoveClient()
    rclpy.spin(node)
    node.destroy_node()


if __name__ == '__main__':
    main()