"""Disband of a group whose member profile was deleted while it still had a turn deferred from before member
homes were recorded. The delete tombstone plus the missing home prove nothing can run that turn, so Disband
settles it; without that proof Disband keeps refusing ``member_home_unknown``."""
import shutil
import sqlite3

import pytest

from gateway import hosted_room_driver as tasks
from gateway import hosted_rooms
from hermes_constants import mark_named_profile_deleted
from persistence.gateway.hosted_rooms import RoomStopPendingError
from persistence_assembly import store_location
from tests.gateway.test_hosted_room_unserved_member_stop import deferred as deferred_fixture

deferred = deferred_fixture


@pytest.fixture
def unserved(tmp_path, deferred):
    """A deferred turn of profile ``two``, which is off the roster and has no recorded home."""
    home = tmp_path.resolve() / 'profiles' / 'two'
    service, db, identity, roster = deferred(home)
    with sqlite3.connect(store_location(db.scope)) as conn:  # as written before member homes were recorded
        conn.execute("DELETE FROM state_meta WHERE key LIKE 'gateway.hosted.member_homes.v1:%'")
    del roster['two']
    return service, db, identity, home


def stop(service):
    service.stop_room('room', cancel_id='room-disbanded', require_acknowledged=True)


def test_a_deleted_members_turn_settles_and_the_room_disbands(unserved):
    service, db, identity, home = unserved
    mark_named_profile_deleted(home)
    shutil.rmtree(home)

    stop(service)

    assert tasks.get_task(db, identity, placement='profile')['status'] == 'cancelled'
    room = hosted_rooms.room_state(db, placement='profile', room_id='room')
    hosted_rooms.disband_room(db, placement='profile', room_id='room', expected_epoch=room['authority_epoch'],
                              expected_gateway_id=hosted_rooms.local_authority_gateway_id())
    room = hosted_rooms.room_state(db, placement='profile', room_id='room', include_disbanded=True)
    assert room['disbanded_at'] is not None


@pytest.mark.parametrize('left', ['home_removed_without_a_tombstone', 'tombstone_with_the_home_still_there'])
def test_without_both_proofs_the_turn_is_kept(unserved, left):
    service, db, identity, home = unserved
    if left == 'home_removed_without_a_tombstone':
        shutil.rmtree(home)
    else:
        mark_named_profile_deleted(home)

    with pytest.raises(RoomStopPendingError) as refused:
        stop(service)

    assert refused.value.reason == 'member_home_unknown'
    assert tasks.get_task(db, identity, placement='profile')['status'] == 'deferred'
