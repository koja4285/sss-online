CREATE TABLE `UserCourse` (
    `UserCourseId` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    `UserId` BIGINT UNSIGNED,
    `CourseId` BIGINT UNSIGNED,
    `CreatedDate` DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`UserCourseId`),
    KEY `UserCourse_UserId_idx` (`UserId`),
    KEY `UserCourse_CourseId_idx` (`CourseId`),
    CONSTRAINT `FK_UserCourse_User` FOREIGN KEY (`UserId`) REFERENCES `User` (`Id`) ON DELETE SET NULL,
    CONSTRAINT `FK_UserCourse_Course` FOREIGN KEY (`CourseId`) REFERENCES `Course` (`CourseId`) ON DELETE SET NULL
) ENGINE = InnoDB DEFAULT CHARSET = utf8;