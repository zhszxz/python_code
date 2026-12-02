class Solution:
    def twoSum(self, nums: list[int], target: int) -> list[int]:
        map={}
        for i in range(len(nums)):
            if nums[i] in map:
                return [map[nums[i]], i]
            map[target - nums[i]] = i
